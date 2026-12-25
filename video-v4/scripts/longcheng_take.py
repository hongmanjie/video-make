"""Offline teaching take with the exact 1.07x reference from the selected audition."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT.parent / 'video-v2/scripts'))
from local_voice_take import digest, offline, share_memory

VOICE_ID = 'longcheng-v31-fixed-107-local'
PRESET = 'voxcpm-longcheng-v31-fixed-107'
REF_HASH = 'ca92a849509db21375a644b238139ac134f4a00ecc073339fe98af29f77907e0'
TEXT_HASH = 'd8390e5e11ee521ea8ab67585678a20de723e8ba64b35352df9bdab785723935'


def inputs():
    folder = ROOT / 'references/voice/longcheng-v31-fixed-107'
    ref = folder / 'reference.wav'
    text = (folder / 'reference-transcript.txt').read_text(encoding='utf-8-sig').strip()
    if digest(ref) != REF_HASH or hashlib.sha256(text.encode()).hexdigest() != TEXT_HASH:
        raise ValueError('Restore the selected Longcheng reference and transcript')
    return dict(reference_wav_path=str(ref), prompt_wav_path=str(ref), prompt_text=text,
                cfg_value=2.0, inference_timesteps=10, seed=42, normalize=False, denoise=False)


def settings(runtime):
    params = inputs()
    config = Path(runtime['ttsConfig'])
    cfg = json.loads(config.read_text(encoding='utf-8-sig'))
    return dict(preset=PRESET, cloningMode='official-ultimate-clone', referenceSpeed=1.07,
                modelLockSha256=digest(cfg['modelLock']), configSha256=digest(config),
                workerSha256=digest(__file__), sharedSha256=digest(ROOT.parent / 'video-v2/scripts/local_voice_take.py'),
                referenceSha256=REF_HASH, promptSha256=REF_HASH, promptTextSha256=TEXT_HASH,
                **{k: v for k,v in params.items() if k not in ('reference_wav_path','prompt_wav_path','prompt_text')})


def run(runtime, work, jobs):
    with tempfile.TemporaryDirectory(dir=work) as staging:
        request = Path(staging) / 'request.json'
        request.write_text(json.dumps(dict(chunks=jobs, settings=settings(runtime))), encoding='utf-8')
        subprocess.run([runtime['ttsPython'],'-B','-u','-X','utf8',__file__,str(request)], check=True,
                       env={**os.environ, 'VOXCPM_TTS_CONFIG':runtime['ttsConfig']})


def worker(request):
    sys.addaudithook(offline)
    job = json.loads(Path(request).read_text(encoding='utf-8'))
    config_path = os.environ['VOXCPM_TTS_CONFIG']
    sys.path.insert(0, str(Path(config_path).parent))
    from common import config, environment, gpu_slot, model_binding, write
    cfg = config()
    os.environ.update(environment(cfg))
    os.environ.update(TQDM_DISABLE='1', GRADIO_ANALYTICS_ENABLED='False')
    if job['settings'] != settings({'ttsConfig':config_path}):
        raise ValueError('Local Longcheng configuration changed during synthesis')
    model_binding(cfg)
    params = inputs()
    import numpy as np
    import soundfile as sf
    import torch
    from voxcpm import VoxCPM
    torch.set_num_threads(4)
    with gpu_slot(cfg, PRESET):
        pipe = VoxCPM.from_pretrained(cfg['modelDir'], load_denoiser=False, optimize=False,
                                     device='cuda', local_files_only=True)
        model = pipe.tts_model
        if model.config.dtype != 'bfloat16' or model.sample_rate != 48000:
            raise RuntimeError('Expected the BF16 48 kHz checkpoint')
        share_memory(model, torch)
        for chunk in job['chunks']:
            print('PHASE', PRESET, chunk['chunkId'], flush=True)
            torch.cuda.empty_cache()
            with torch.no_grad():
                audio = pipe.generate(text=chunk['text'], **params)
            if (model.last_successful_seed != params['seed'] or audio.ndim != 1
                    or len(audio) < model.sample_rate or not np.isfinite(audio).all()):
                raise ValueError(f"Invalid audio or seed for {chunk['chunkId']}")
            path = Path(chunk['output'])
            staging = path.with_suffix('.pending.wav')
            sf.write(staging, audio, model.sample_rate, subtype='FLOAT')
            staging.replace(path)
            write(path.with_suffix('.json'), dict(parameters=dict(params,text=chunk['text']),
                  promptSha256=REF_HASH, actualSeed=model.last_successful_seed, sampleRate=model.sample_rate,
                  durationSec=len(audio)/model.sample_rate, outputSha256=digest(path), preset=PRESET,
                  settings=job['settings']))


if __name__ == '__main__':
    worker(sys.argv[1])
