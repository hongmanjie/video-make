"""VoxCPM2's official Ultimate Cloning (reference + prompt audio/transcript) for v2 fallback."""
import json
import os
from pathlib import Path
import sys


def main(request_file):
    import numpy as np
    import soundfile as sf
    import torch
    from voxcpm import VoxCPM

    job = json.loads(Path(request_file).read_text(encoding="utf-8"))
    sys.path.insert(0, job["shared"])
    from common import config, gpu_slot, model_binding, reference_binding, sha, write
    cfg = config()
    model_binding(cfg)
    binding = reference_binding(job["reference"], cfg)
    if sha(binding["promptAudio"]) != binding["promptSha256"]:
        raise ValueError("The registered voice prompt changed.")
    prompt_text = str(binding.get("promptText") or "").strip()
    if not prompt_text:
        raise ValueError("The registered voice reference is missing promptText for official ultimate cloning.")
    torch.set_num_threads(4)
    with gpu_slot(cfg, "video-v2 ultimate VoxCPM2 fallback"):
        print("PHASE loading-VoxCPM2-ultimate-fallback", flush=True)
        pipe = VoxCPM.from_pretrained(cfg["modelDir"], load_denoiser=False, optimize=False,
                                       device="cuda", local_files_only=True)
        if pipe.tts_model.config.dtype != "bfloat16":
            raise RuntimeError("The deployed checkpoint must use the locked BF16 speech model.")
        for chunk in job["chunks"]:
            params = {
                "text": chunk["text"],
                "prompt_wav_path": binding["promptAudio"],
                "prompt_text": prompt_text,
                "reference_wav_path": binding["promptAudio"],
                "cfg_value": 2.0,
                "inference_timesteps": 10,
                "seed": 42,
                "normalize": False,
                "denoise": False,
            }
            print(f"PHASE synthesizing-local {chunk['chunkId']}", flush=True)
            with torch.no_grad():
                audio = pipe.generate(**params)
            rate = pipe.tts_model.sample_rate
            if audio.ndim != 1 or not np.isfinite(audio).all() or len(audio) < rate:
                raise ValueError(f"{chunk['chunkId']}: VoxCPM2 returned invalid audio.")
            actual_seed = pipe.tts_model.last_successful_seed
            if actual_seed != params["seed"]:
                raise ValueError(f"{chunk['chunkId']}: VoxCPM2 did not retain the locked seed.")
            output = Path(chunk["output"])
            staging = output.with_suffix(".pending.wav")
            sf.write(staging, audio, rate, subtype="PCM_16")
            os.replace(staging, output)
            write(output.with_suffix(".json"), {"parameters": params, "promptSha256": binding["promptSha256"],
                                                "sampleRate": rate, "durationSec": len(audio) / rate, "actualSeed": actual_seed})


if __name__ == "__main__":
    main(sys.argv[1])
