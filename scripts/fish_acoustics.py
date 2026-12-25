"""Local CPU measurements for selecting unmodified Fish WAVs. Called in the speaker runtime."""
import json, sys
from pathlib import Path
import librosa
import numpy as np
import torch


def measure(path, model):
    y, sr = librosa.load(str(path), sr=24000)
    vector = model.extract_speaker_embedding(y,sr).float().cpu().flatten()
    vector = torch.nn.functional.normalize(vector,dim=0)
    if not torch.isfinite(vector).all() or not torch.any(vector):
        raise ValueError('Invalid speaker embedding')
    # 20 ms RMS, relative to speech. Include leading/trailing dead air.
    rms = librosa.feature.rms(y=y, frame_length=480, hop_length=480, center=False)[0]
    level = float(np.percentile(rms,85))
    active = np.flatnonzero(rms > max(.00015,level*.054))
    gap = int(np.diff(np.r_[-1,active,len(rms)]).max()-1)*20
    # Keep voiced frames. F0 is a relative ranking signal, never a pitch correction.
    mono = librosa.resample(y,orig_sr=sr,target_sr=12000)
    f0 = librosa.yin(mono, fmin=85, fmax=510, sr=12000, frame_length=768, hop_length=240)
    keep = active[(rms[active] > level*.26) & (f0[active]>90) & (f0[active]<490)]
    def median(indices):
        return round(float(np.median(f0[indices])),2) if len(indices)>=6 else None
    first = int(keep[0]) if len(keep) else 0
    last = int(keep[-1]) if len(keep) else 0
    sustained = [median(keep[(keep>=i)&(keep<i+10)]) for i in range(first,first+54,3)]
    return dict(embedding=vector.tolist(), pitch=median(keep),head=median(keep[keep<first+125]),
                tail=median(keep[keep>last-125]), onset=max(filter(None,sustained),default=None),
                speechDb=round(20*float(np.log10(max(level,1e-9))),2),silenceMs=gap)


if __name__=='__main__':
    job=json.loads(sys.stdin.buffer.read())
    sys.path.insert(0,job['model'])
    from local_speaker_encoder import LocalSpeakerEncoder
    torch.set_num_threads(4)
    encoder=LocalSpeakerEncoder.from_pretrained(job['model'],device='cpu',dtype=torch.float32)
    print(json.dumps([measure(Path(p),encoder) for p in job['files']],allow_nan=False))
