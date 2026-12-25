"""Extract a lightweight low-frequency energy envelope. Does not separate vocals or mix audio."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
import numpy as np


def envelope(samples, sample_rate=8000, hz=20):
    # Bass weighting reduces speech influence; it is not source separation or a BPM claim.
    size, hop = 2048, sample_rate // hz
    frequencies = np.fft.rfftfreq(size, 1/sample_rate)
    band = (frequencies >= 45) & (frequencies <= 200)
    window = np.hanning(size)
    values=[]
    for i in range(0, len(samples), hop):
        block=np.zeros(size); n=min(size, len(samples)-i); block[:n]=samples[i:i+n]
        values.append(float(np.sqrt(np.mean(np.abs(np.fft.rfft(block*window))[band]**2))))
    if not values: raise ValueError('Empty audio.')
    values=np.asarray(values)
    high=float(np.percentile(values, 95))
    if high <= 1e-8: return [0.0]*len(values)
    low=float(np.percentile(values, 15))
    energy=np.clip((values-low)/max(high-low, 1e-8),0,1)
    smooth=[]; current=0.0
    for value in energy:
        current += (float(value)-current)*(.55 if value>current else .16)
        smooth.append(round(current,4))
    return smooth


def kick_events(samples, sample_rate=8000):
    """Measure low-band attacks, compensating timestamps for centered FFT windows.

    Transients are not a claim of perfect drum/vocal separation. Suppress duplicate hits.
    """
    size, hop = 512, round(sample_rate*.01)
    padded = np.pad(samples, (size//2, size//2))
    frequencies = np.fft.rfftfreq(size, 1/sample_rate)
    band = (frequencies >= 45) & (frequencies <= 190)
    window = np.hanning(size)
    energy=[]
    for at in range(0, len(samples), hop):
        spectrum=np.abs(np.fft.rfft(padded[at:at+size]*window))
        energy.append(float(np.sqrt(np.mean(spectrum[band]**2))))
    if not energy or max(energy)<1e-6: return []
    energy=np.asarray(energy)
    attack=np.maximum(energy-np.roll(energy, 3), 0)
    attack[:3]=0
    scale=float(np.percentile(attack,95))
    if scale<1e-6: return []
    scores=np.clip(attack/scale,0,1)
    minimum_energy=np.percentile(energy,40)
    candidates=[i for i in range(3,len(scores)-3) if scores[i]>=.32 and
        attack[i] == max(attack[i-3:i+4]) and energy[i] >= minimum_energy]
    chosen=[]
    for i in sorted(candidates,key=lambda k:attack[k],reverse=True):
        if all(abs(i-j)*hop/sample_rate >= .32 for j in chosen): chosen.append(i)
    return [{'timeMs':round(i*hop/sample_rate*1000), 'strength':round(float(scores[i]),3)}
            for i in sorted(chosen)]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--ffmpeg',default='ffmpeg')
    args=p.parse_args()
    decoded=subprocess.run([args.ffmpeg,'-v','error','-i',str(args.input),'-vn','-ac','1',
        '-ar','8000','-f','f32le','pipe:1'],capture_output=True,check=True,timeout=120)
    samples=np.frombuffer(decoded.stdout,dtype='<f4')
    result={'version':2,'sampleHz':20,'durationMs':round(len(samples)/8),
        'sourceSha256':hashlib.sha256(args.input.read_bytes()).hexdigest().upper(),
        'sourceName':args.input.name,'method':'45–190Hz transient peaks at 10ms resolution, 320ms separation; no vocal separation',
        'beats':kick_events(samples),'values':envelope(samples)}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps({**{k:v for k,v in result.items() if k not in ('values','beats')},'beatCount':len(result['beats'])},ensure_ascii=False))


if __name__=='__main__': main()
