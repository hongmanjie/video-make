"""Versioned local narration. Leave the pinned A worker and its receipts untouched."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import local_voice_take as legacy
from local_voice_take import MAGIC_A, MAGIC_ID, digest

MAGIC_B = "voxcpm-magic-podcast-b-v1"
LOCAL_PRESETS = (MAGIC_A, MAGIC_B)
PROMPT_HASH = "a4a7c926f444c7b90dfd563acd0934bbf03d791e71ad4c066ef993b6abe92346"


def inputs(preset):
    params = legacy.inputs(MAGIC_A if preset == MAGIC_B else preset)
    if preset == MAGIC_B:
        prompt = Path(params["prompt_wav_path"]).with_name("prompt-podcast-b.wav")
        if digest(prompt) != PROMPT_HASH:
            raise ValueError("Podcast B speech prompt changed")
        params["prompt_wav_path"] = str(prompt)
    return params


def settings(runtime, preset):
    if preset != MAGIC_B:
        return legacy.settings(runtime, preset)
    params = inputs(preset)
    return dict(legacy.settings(runtime, MAGIC_A), preset=preset, promptSha256=digest(params["prompt_wav_path"]),
                baseWorkerSha256=digest(legacy.__file__), workerSha256=digest(__file__))


def boundary(i, n):
    # Half of each paragraph gap, in ms. Never retime speech.
    def half(k):
        return 220 if k == 1 else 255 if k == 2 else 250
    return [half(i) if i else 0, half(i+1) if i+1 < n else 0]


def edges(x, limits):
    import numpy as np
    # Use the same 10 ms envelope and 120 ms handles as the approved audition.
    blocks = x[:len(x)//480*480].reshape(-1,480).astype('float64')
    level = np.sqrt((blocks*blocks).mean(1))
    voiced = np.flatnonzero(level > np.percentile(level,85)*.046)
    if not len(voiced):
        raise ValueError("Empty narration")
    left, right = limits
    if right:
        end = (voiced[-1]+1)*480
        x = x[:end+5760].copy()
        x[-480:] *= np.linspace(1,0,480)
        x = np.pad(x, (0, right*48-(len(x)-end)))
    if left:
        start = voiced[0]*480
        x = x[max(0,start-5760):].copy()
        x[:480] *= np.linspace(0,1,480)
        x = np.pad(x, (left*48-min(start,5760),0))
    return x


def run(runtime, preset, work, jobs):
    if preset != MAGIC_B:
        return legacy.run(runtime, preset, work, jobs)
    with tempfile.TemporaryDirectory(dir=work) as folder:
        request = Path(folder).resolve() / "take.json"
        request.write_text(json.dumps(dict(jobs=jobs, settings=settings(runtime,preset))), "utf8")
        subprocess.run([runtime["ttsPython"], "-B", "-u", "-X", "utf8", str(Path(__file__).resolve()),
                        str(request)], check=True, env={**os.environ, "VOXCPM_TTS_CONFIG":runtime["ttsConfig"]})


def worker(path):
    sys.addaudithook(legacy.offline)
    request = json.loads(Path(path).read_text("utf8"))
    runtime = {"ttsConfig":os.environ["VOXCPM_TTS_CONFIG"]}
    sys.path.insert(0,str(Path(runtime["ttsConfig"]).parent))
    from common import config, environment, gpu_slot, model_binding, reference_binding, write
    cfg = config()
    os.environ.update(environment(cfg))
    os.environ.update(TQDM_DISABLE="1", GRADIO_ANALYTICS_ENABLED="False")
    params = inputs(MAGIC_B)
    if settings(runtime, MAGIC_B) != request["settings"]:
        raise ValueError("Podcast B settings changed")
    model_binding(cfg)
    reference_binding(params["reference_wav_path"],cfg)
    import torch
    import numpy as np
    import soundfile as sf
    from voxcpm import VoxCPM
    torch.set_num_threads(4)
    with gpu_slot(cfg, MAGIC_B):
        pipe = VoxCPM.from_pretrained(cfg["modelDir"],load_denoiser=False,optimize=False,
                                     device="cuda",local_files_only=True)
        model = pipe.tts_model
        if model.config.dtype != "bfloat16" or model.sample_rate != 48000:
            raise RuntimeError("Expected BF16 48 kHz")
        legacy.share_memory(model,torch)
        for job in request["jobs"]:
            print("PHASE",MAGIC_B,job["chunkId"],flush=True)
            torch.cuda.empty_cache()
            with torch.no_grad():
                audio = pipe.generate(text=job["text"],**params)
            if (model.last_successful_seed != params["seed"] or audio.ndim != 1
                    or len(audio)<48000 or not np.isfinite(audio).all()):
                raise ValueError("Invalid synthesis")
            dest = Path(job["output"])
            temp = dest.with_suffix(".pending.wav")
            sf.write(temp,audio,48000,subtype="PCM_16")
            raw = digest(temp)
            samples = edges(sf.read(temp)[0],job["boundaryMs"])
            sf.write(temp,samples,48000,subtype="PCM_16")
            temp.replace(dest)
            write(dest.with_suffix(".json"),dict(parameters=dict(params,text=job["text"]),
                  promptSha256=PROMPT_HASH,actualSeed=model.last_successful_seed,sampleRate=48000,
                  durationSec=len(samples)/48000,outputSha256=digest(dest),preset=MAGIC_B,
                  synthesizedSha256=raw,boundaryMs=job["boundaryMs"],settings=request["settings"]))


if __name__ == "__main__":
    worker(sys.argv[1])
