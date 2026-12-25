"""Offline, fixed VoxCPM2 takes used by the v2 and teaching workflows."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MAGIC_A = "voxcpm-magic-a-v1"
EXPLAINER = "voxcpm-explainer-v2"
MAGIC_ID = "magic-voice-ultimate-20261204"
EXPLAINER_ID = "minimax-explainer-v2-fish-icl"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inputs(preset):
    if preset == MAGIC_A:
        folder = ROOT / "references/voice/magic-voice-20261204"
        reference = folder / "reference.wav"
        prompt = folder / "prompt-dec12-a.wav"
        expected_ref = "02198db39f42977ee5fc7f59a23c1f483339cea94ea9a7067ec3281cde67e7fe"
        expected_prompt = "1e1d1af77d88cbd84ead2ad1d5e8a885db4cd2f290c16c7bd44dbef01938c274"
        caption = "终结天下，Neon 的速度，六点二 Sol 的额度，Fable 五点二的能力，这就是 OpenAI 刚刚发布的全新旗舰模型 GPT 六点三 Astra。"
        guidance = 1.78
    elif preset == EXPLAINER:
        folder = ROOT.parent / "video-v4/references/voice/minimax-explainer-v2"
        reference = prompt = folder / "reference.wav"
        expected_ref = expected_prompt = "c9e6cace332c5dcd1b0a1d6d58e78efe4a0c3f46fbb2149747fa17dc657d4d71"
        caption = (folder / "reference-transcript.txt").read_text(encoding="utf-8-sig").strip()
        if hashlib.sha256(caption.encode()).hexdigest() != "fa2307c5bd278864d763201754d4f7df79ebe4f84894c15215239e0df818a1bb":
            raise ValueError("Explainer transcript changed")
        guidance = 2.0
    else:
        raise ValueError("Unknown local voice preset")
    if digest(reference) != expected_ref or digest(prompt) != expected_prompt:
        raise ValueError(f"{preset}: reference or speech prompt changed")
    return dict(reference_wav_path=str(reference), prompt_wav_path=str(prompt), prompt_text=caption,
                cfg_value=guidance, inference_timesteps=10, seed=42, normalize=False, denoise=False)


def settings(runtime, preset):
    params = inputs(preset)
    cfg = json.loads(Path(runtime["ttsConfig"]).read_text(encoding="utf-8-sig"))
    return dict(preset=preset, cloningMode="official-ultimate-clone",
                modelLockSha256=digest(cfg["modelLock"]), configSha256=digest(runtime["ttsConfig"]),
                workerSha256=digest(__file__), referenceSha256=digest(params["reference_wav_path"]),
                promptSha256=digest(params["prompt_wav_path"]),
                promptTextSha256=hashlib.sha256(params["prompt_text"].encode()).hexdigest(),
                **{k:v for k,v in params.items() if k not in ("reference_wav_path","prompt_wav_path","prompt_text")})


def run(runtime, preset, work, jobs):
    with tempfile.TemporaryDirectory(dir=work) as staging:
        request = Path(staging) / "take.json"
        request.write_text(json.dumps(dict(preset=preset, chunks=jobs, settings=settings(runtime,preset))),
                           encoding="utf-8")
        subprocess.run([runtime["ttsPython"], "-B", "-u", "-X", "utf8", str(Path(__file__).resolve()),
                        str(request)], check=True, env={**os.environ, "VOXCPM_TTS_CONFIG":runtime["ttsConfig"]})


def share_memory(m, torch):
    # Match the audition's device placement. Keep AudioVAE in float32.
    for lm in (m.base_lm, m.residual_lm):
        lm.kv_cache = None
        lm.setup_cache(1, 2304, "cpu" if lm is m.residual_lm else "cuda", torch.bfloat16)
    embedding = m.base_lm.embed_tokens.cpu()
    embed = embedding.forward
    embedding.forward = lambda ids: embed(ids.cpu()).to(ids.device)
    vae = m.audio_vae.cpu()
    if next(vae.parameters()).dtype != torch.float32:
        raise RuntimeError("AudioVAE must retain float32")
    encode, decode = vae.encode, vae.decode
    vae.encode = lambda x, *args, **kw: encode(x.cpu(), *args, **kw)
    vae.decode = lambda x, *args, **kw: decode(x.cpu(), *args, **kw)
    residual = m.residual_lm.cpu()
    prefill, step = residual.forward, residual.forward_step

    def cpu_prefill(inputs_embeds, is_causal=True):
        feats, caches = prefill(inputs_embeds.cpu(), is_causal)
        return feats.to("cuda"), caches

    def cpu_step(inputs_embeds, position_id):
        return step(inputs_embeds.cpu(), position_id.cpu()).to("cuda")

    residual.forward = cpu_prefill
    residual.forward_step = cpu_step
    torch.cuda.empty_cache()


def offline(event, args):
    if event == "socket.connect" and args[0].family in (socket.AF_INET, socket.AF_INET6):
        raise PermissionError("Local synthesis cannot open a network connection")


def worker(request):
    sys.addaudithook(offline)
    job = json.loads(Path(request).read_text(encoding="utf-8"))
    preset = job["preset"]
    runtime = {"ttsConfig":os.environ["VOXCPM_TTS_CONFIG"]}
    sys.path.insert(0, str(Path(runtime["ttsConfig"]).parent))
    from common import config, environment, gpu_slot, model_binding, reference_binding, write
    cfg = config()
    os.environ.update(environment(cfg))
    os.environ.update(TQDM_DISABLE="1", GRADIO_ANALYTICS_ENABLED="False")
    if job["settings"] != settings(runtime, preset):
        raise ValueError("Local preset changed during synthesis")
    model_binding(cfg)
    params = inputs(preset)
    if preset == MAGIC_A:
        reference_binding(params["reference_wav_path"], cfg)
    import numpy as np
    import soundfile as sf
    import torch
    from voxcpm import VoxCPM
    torch.set_num_threads(4)
    with gpu_slot(cfg, preset):
        pipe = VoxCPM.from_pretrained(cfg["modelDir"], load_denoiser=False, optimize=False,
                                     device="cuda", local_files_only=True)
        model = pipe.tts_model
        if model.config.dtype != "bfloat16" or model.sample_rate != 48000:
            raise RuntimeError("Expected the BF16 48 kHz checkpoint")
        share_memory(model, torch)
        for chunk in job["chunks"]:
            print("PHASE", preset, chunk["chunkId"], flush=True)
            torch.cuda.empty_cache()
            with torch.no_grad():
                audio = pipe.generate(text=chunk["text"], **params)
            if (model.last_successful_seed != params["seed"] or audio.ndim != 1
                    or len(audio) < model.sample_rate or not np.isfinite(audio).all()):
                raise ValueError(f"{chunk['chunkId']}: invalid audio or unexpected seed")
            path = Path(chunk["output"])
            staging = path.with_suffix(".pending.wav")
            sf.write(staging, audio, model.sample_rate, subtype="PCM_16")
            staging.replace(path)
            write(path.with_suffix(".json"), dict(parameters=dict(params, text=chunk["text"]),
                  promptSha256=job["settings"]["promptSha256"], actualSeed=model.last_successful_seed,
                  sampleRate=model.sample_rate, durationSec=len(audio)/model.sample_rate,
                  outputSha256=digest(path), preset=preset, settings=job["settings"]))


if __name__ == "__main__":
    worker(sys.argv[1])
