"""Select and resume a single synthesis backend for one unaltered narration track."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import wave
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

from episode_paths import PROJECT_DIR, resolve_episode_dir
import fish_delivery
import podcast_take as takes
from fish_gateway import DEFAULT_GATEWAY_SPEED, LEGACY_GATEWAY_SPEED, FishGateway, GatewayUnavailable, INITIAL_SPEED, SETTINGS, clip_facts
from narration_pace import UNITS, gateway_pace_ok, script_facts, target
from tts_direction import FISH, LEGACY_ROUTE, LOCAL, PLAN, RECEIPT, ROUTE, compile_plan, enabled, format_voxcpm_control
from voiceover_pipeline import atomic_json, exclusive_run, read_json

LOCAL_SETTINGS = {"cfg_value": 2.0, "inference_timesteps": 10, "seed": 42,
                  "normalize": False, "denoise": False}
WAV_RE = re.compile(r"[a-zA-Z0-9_-]+")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def signature(value):
    return sha(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def raw_directory(episode):
    return episode / "input/raw_voice_chunks"


def generation_path(episode):
    return raw_directory(episode) / RECEIPT


def dependencies(episode):
    return [episode / PLAN]


def read_plan(episode, content, manifest):
    from spoken_aliases import effective_spoken_alias_pairs, spoken_sentences, text_policy
    review = read_json(episode / content.get("NARRATION_REVIEW_FILE", "data/narration_review.json"))
    sentences = spoken_sentences(content["NARRATION_SENTENCES"], effective_spoken_alias_pairs(content, review),
                                 policy=text_policy(content), sentence_pauses=content.get("TTS_SENTENCE_PAUSES"))
    return compile_plan(episode, content, manifest["chunks"], sentences)


def chunk_signature(chunk, engine, reference_sha, settings, speed, *, route=LEGACY_ROUTE):
    return signature({"route": route, "engine": engine, "reference": reference_sha, "settings": settings,
                      "speed": speed, "chunk": chunk})


def read_cached(audio, key):
    record = audio.with_suffix(".json")
    try:
        facts = read_json(record)
        if facts.get("generationSignature") == key and facts.get("outputSha256") == sha(audio.read_bytes()):
            return facts
    except (OSError, ValueError, AttributeError):
        pass
    return None


def row_for(chunk, key, engine, reference_sha, audio, details):
    pcm = audio.read_bytes()
    rate, seconds = clip_facts(pcm)
    pace = len(UNITS.findall(chunk["text"])) / seconds
    low, high = (3, 9) if engine == FISH else (2.5, 9)
    if not low <= pace <= high:
        raise ValueError(f"{chunk['chunkId']}: {engine} returned {pace:.2f} spoken units/s. Check for truncated or repeated words.")
    return {**details, "chunkId": chunk["chunkId"], "engine": engine, "generationSignature": key,
            "textSha256": sha(chunk["text"].encode()), "referenceSha256": reference_sha,
            "sentenceIndexes": chunk["sentenceIndexes"], "outputSha256": sha(pcm), "sampleRate": rate,
            "durationSec": seconds, "rateCheck": {"status": "passed", "unitsPerSecond": pace,
                                                 "minUnitsPerSecond": low, "maxUnitsPerSecond": high}}


def stored_credential(runtime):
    key = os.environ.get("VIDEO_V2_XT_API_KEY") or os.environ.get("XT_API_KEY")
    if key or os.name != "nt":
        return key
    protected = Path(os.environ.get("LOCALAPPDATA", Path.home())) / runtime["fishGatewayKeyFile"]
    if not protected.is_file():
        return None
    from fish_gateway import dpapi
    try:
        return dpapi(protected.read_bytes()).decode("utf-8").strip()
    except (OSError, UnicodeError):
        return None


def local_job(runtime, reference, work, chunks):
    request = {"reference": str(reference), "shared": str(Path(runtime["ttsConfig"]).parent), "chunks": chunks}
    with tempfile.NamedTemporaryFile(dir=work, suffix=".json", delete=False) as handle:
        path = Path(handle.name)
    try:
        atomic_json(path, request)
        subprocess.run([runtime["ttsPython"], "-B", "-X", "utf8", "-u",
                        str(PROJECT_DIR / "scripts/voxcpm_directed.py"), str(path)], check=True,
                       env={**os.environ, "VOXCPM_TTS_CONFIG": runtime["ttsConfig"], "HF_HUB_OFFLINE": "1",
                            "TRANSFORMERS_OFFLINE": "1", "TQDM_DISABLE": "1"})
    finally:
        path.unlink(missing_ok=True)


def cadence_error(rate, target, previous):
    """Balance the reference pace and the audible step from the preceding group."""
    return max(abs(rate/target-1), abs(rate/previous-1) if previous else 0)


def selected_gateway_pass(episode, client, manifest, reference_sha, speed, forced, nonce):
    from fish_selection import select
    fixed, destinations = {}, {}
    for chunk in manifest["chunks"]:
        cid = chunk["chunkId"]
        key = chunk_signature(chunk, FISH, reference_sha, SETTINGS, speed, route=manifest["routingPolicy"])
        audio = cache_file(episode, key)
        destinations[cid] = audio, key
        previous = read_cached(audio, key)
        if cid not in forced and previous and previous.get("selectionPolicy")==manifest["fishSelection"]:
            fixed[cid] = audio, previous
    chosen = select(episode, client, client.reference_path, manifest["chunks"], speed, forced, nonce, fixed,
                    policy=manifest["fishSelection"])
    rows = []
    for take in chosen:
        chunk = take["chunk"]
        cid = chunk["chunkId"]
        audio,key = destinations[cid]
        if cid in fixed:
            rows.append(fixed[cid])
            continue
        row = row_for(chunk,key,FISH,reference_sha,take["path"],take["meta"])
        row.update(spokenSyllablesPerSec=take["rate"],selectionPolicy=manifest["fishSelection"],
                   selectionTake=take["number"])
        if "delivery" in take:
            row["delivery"] = take["delivery"]
        temporary = audio.with_suffix(".pending.wav")
        shutil.copyfile(take["path"],temporary)
        temporary.replace(audio)
        atomic_json(audio.with_suffix(".json"),row)
        rows.append((audio,row))
    return rows


def gateway_pass(episode, client, manifest, reference_sha, speed, forced, nonce):
    if manifest.get("fishSelection") in ("fish-seams-1", fish_delivery.POLICY):
        return selected_gateway_pass(episode,client,manifest,reference_sha,speed,forced,nonce)
    from narration_pace import FISH_BASE_SYLLABLES_PER_SEC, FISH_RETRY_DRIFT_THRESHOLD, spoken_syllables
    target_sps = FISH_BASE_SYLLABLES_PER_SEC * (speed / LEGACY_GATEWAY_SPEED)
    rows = []
    for chunk in manifest["chunks"]:
        key = chunk_signature(chunk, FISH, reference_sha, SETTINGS, speed, route=manifest["routingPolicy"])
        audio = cache_file(episode, key)
        cached = None if chunk["chunkId"] in forced else read_cached(audio, key)
        if cached is None:
            print(f"PHASE fish-gateway {chunk['chunkId']} {speed:.4f}x", flush=True)
            signal, details = client.synthesize(chunk["fishText"], speed, f"{episode.name}:{key}:{nonce}",
                                                chunk_id=chunk["chunkId"])
            syllables = spoken_syllables(chunk["text"])
            best_signal, best_details = signal, details
            best_sps = syllables / max(0.01, details["durationSec"])
            continuous = manifest.get("continuousFish") and syllables >= 30
            previous = rows[-1][1].get("spokenSyllablesPerSec") if continuous and rows else None
            threshold = .08 if continuous else FISH_RETRY_DRIFT_THRESHOLD
            first_error = cadence_error(best_sps, target_sps, previous)
            if syllables >= 12 and first_error > threshold:
                print(
                    f"PHASE fish-gateway-retry {chunk['chunkId']} ({best_sps:.2f} syl/s vs target {target_sps:.2f})",
                    flush=True,
                )
                try:
                    retry_sig, retry_det = client.synthesize(
                        chunk["fishText"], speed, f"{episode.name}:{key}:{nonce}:pace-retry-1",
                        chunk_id=chunk["chunkId"], pace_retry=True
                    )
                    retry_sps = syllables / max(0.01, retry_det["durationSec"])
                    if cadence_error(retry_sps, target_sps, previous) < first_error:
                        best_signal, best_details, best_sps = retry_sig, retry_det, retry_sps
                except (GatewayUnavailable, ValueError):
                    print("WARNING Fish pace retry failed. Keeping the first Fish take.", flush=True)
            temporary = audio.with_suffix(".pending.wav")
            try:
                temporary.write_bytes(best_signal)
                cached = row_for(chunk, key, FISH, reference_sha, temporary, best_details)
                cached["spokenSyllablesPerSec"] = round(best_sps, 3)
                temporary.replace(audio)
                atomic_json(audio.with_suffix(".json"), cached)
            finally:
                temporary.unlink(missing_ok=True)
        if manifest.get("continuousFish") and rows:
            previous = rows[-1][1].get("spokenSyllablesPerSec")
            current = cached.get("spokenSyllablesPerSec")
            if previous and current and abs(current/previous-1) > .08:
                print(f"WARNING review Fish seam before {chunk['chunkId']}: {previous:.2f} to {current:.2f} syllables/s", flush=True)
        rows.append((audio, cached))
    return rows


def cache_file(episode, key):
    folder = episode / "input/.tts-routes"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / (key + ".wav")


def local_pass(episode, runtime, reference, manifest, reference_sha, forced):
    route = manifest["routingPolicy"]
    local_preset = route in takes.LOCAL_PRESETS
    if local_preset:
        settings = takes.settings(runtime, route)
        if reference_sha != settings["referenceSha256"] or manifest["voiceId"] != takes.MAGIC_ID:
            raise ValueError("Unexpected speaker for local narration")
    else:
        cfg = read_json(Path(runtime["ttsConfig"]))
        settings = {**LOCAL_SETTINGS, "modelLockSha256": sha(Path(cfg["modelLock"]).read_bytes()),
                    "configSha256": sha(Path(runtime["ttsConfig"]).read_bytes()),
                    "workerSha256": sha((PROJECT_DIR / "scripts/voxcpm_directed.py").read_bytes()),
                    "cloningMode": "official-ultimate-clone"}
    jobs = []
    rows = []
    for chunk in manifest["chunks"]:
        key = chunk_signature(chunk, LOCAL, reference_sha, settings, 1.0, route=manifest["routingPolicy"])
        audio = cache_file(episode, key)
        cached = None if chunk["chunkId"] in forced else read_cached(audio, key)
        if cached is None:
            job = {"chunkId": chunk["chunkId"], "text": chunk["text"], "output": ""}
            if route == takes.MAGIC_B:
                job["boundaryMs"] = chunk["boundaryMs"]
            jobs.append(job)
        rows.append((audio, key, chunk, cached))
    if jobs:
        with tempfile.TemporaryDirectory(dir=episode / "input/.tts-routes") as folder:
            work = Path(folder)
            for job in jobs:
                job["output"] = str(work / f"{job['chunkId']}.wav")
            try:
                if local_preset:
                    takes.run(runtime, route, work, jobs)
                else:
                    local_job(runtime, reference, work, jobs)
            finally:
                for audio, key, chunk, cached in rows:
                    fresh = work / f"{chunk['chunkId']}.wav"
                    details_path = fresh.with_suffix(".json")
                    if cached is None and fresh.is_file() and details_path.is_file():
                        details = read_json(details_path)
                        updated = row_for(chunk, key, LOCAL, reference_sha, fresh, details)
                        fresh.replace(audio)
                        atomic_json(audio.with_suffix(".json"), updated)
    return [(audio, read_cached(audio, key)) for audio, key, _, _ in rows], settings


def select_gateway(episode, client, manifest, reference_sha, units, rate_target, forced, nonce,
                   initial=None, *, recalibrate=True):
    voice = manifest["voiceId"]
    aim = rate_target - .03 if voice == "longanhuan-ultimate-20261203" and rate_target == 5.8 else rate_target
    speed = initial or INITIAL_SPEED[voice] * aim / 5.8
    tried = []
    result = None
    best_rank = (True, float("inf"))
    for _ in range(3 if recalibrate else 1):
        speed = round(min(2., max(.5, speed)), 4)
        if any(attempt["speed"] == speed for attempt in tried):
            break
        try:
            rows = gateway_pass(episode, client, manifest, reference_sha, speed, forced, nonce)
        except GatewayUnavailable as exc:
            if result is None:
                raise
            tried.append({"speed": speed, "gatewayError": str(exc)})
            break
        measured = units / sum(row["durationSec"] for _, row in rows)
        tried.append({"speed": speed, "unitsPerSecond": measured})
        acceptable = gateway_pace_ok(measured, rate_target)
        rank = (not acceptable, abs(measured - aim))
        if rank < best_rank:
            best_rank = rank
            result = rows
        if acceptable and (voice != 'longanhuan-ultimate-20261203' or measured <= rate_target + .04):
            break
        # Each gateway speed requests a fresh take. Use all observed durations
        # to moderate the next estimate after an unusually fast or slow read.
        speed = aim * sum(attempt["speed"] / attempt["unitsPerSecond"] for attempt in tried) / len(tried)
    return result, tried


def publish(episode, manifest, engine, reference, settings, rows, *, reason=None, trials=None):
    raw = raw_directory(episode)
    raw.mkdir(parents=True, exist_ok=True)
    records = []
    for audio, row in rows:
        dest = raw / (row["chunkId"] + ".wav")
        pending = dest.with_suffix(".pending.wav")
        shutil.copyfile(audio, pending)
        pending.replace(dest)
        records.append(row)
    receipt = {"version": 1, "status": "completed", "routingPolicy": manifest["routingPolicy"], "engine": engine,
               "cloningMode": "manual-tag-reference" if engine == FISH else "official-ultimate-clone",
               "voiceId": manifest["voiceId"], "referenceAudio": str(reference),
               "referenceSha256": sha(reference.read_bytes()), "manifestSha256": signature(manifest),
               "settings": settings, "fallbackReason": reason, "gatewayCalibration": trials, "chunks": records}
    atomic_json(generation_path(episode), receipt)
    print(f"PHASE generation-completed {engine}", flush=True)
    return receipt


def generate(episode, runtime, content, profile, *, chunk_ids=(), force=False):
    manifest = read_json(episode / "input/tts_chunks.json")
    route = content["TTS_ROUTING_POLICY"]
    if manifest.get("fishSelection") != content.get("TTS_FISH_SELECTION"):
        raise ValueError("Rebuild the Fish selection manifest.")
    if manifest.get("routingPolicy") != route or manifest.get("paceTarget") != target(content):
        raise ValueError("Rebuild the directed TTS manifest.")
    if any(chunk.get(field) != row[field] for chunk, row in zip(
            manifest["chunks"], read_plan(episode, content, manifest)) for field in row):
        raise ValueError("The direction plan changed. Rebuild the TTS manifest.")
    ids = [chunk["chunkId"] for chunk in manifest["chunks"]]
    if (not ids or len(set(ids)) != len(ids) or any(not WAV_RE.fullmatch(i) for i in ids)
            or set(chunk_ids) - set(ids)):
        raise ValueError("Empty manifest or invalid/unknown TTS chunk IDs.")
    try:
        current = read_json(generation_path(episode))
    except (OSError, ValueError):
        current = {}
    matching = (current.get("manifestSha256") == signature(manifest)
                and current.get("voiceId") == manifest["voiceId"])
    if matching and not chunk_ids and not force and not receipt_errors(episode, content, manifest, current):
        if current["engine"] == LOCAL and route not in takes.LOCAL_PRESETS:
            print("WARNING reusing local VoxCPM2 fallback. Fish voice and direction may differ.", flush=True)
        print(f"REUSE complete {current['engine']} narration", flush=True)
        return current
    if chunk_ids and not matching:
        raise ValueError("Generate the whole narration after changing its text, labels or voice.")
    forced = set(chunk_ids) if chunk_ids else (set(ids) if force else set())
    nonce = uuid.uuid4().hex if forced else ""
    pinned = current.get("engine") if chunk_ids or (matching and not force) else None
    assets = profile["assets"]
    reference = (PROJECT_DIR / assets["reference"]["path"]).resolve()
    transcript = PROJECT_DIR / assets["transcript"]["path"]
    reference_sha = sha(reference.read_bytes())
    if route in takes.LOCAL_PRESETS:
        rows, settings = local_pass(episode, runtime, reference, manifest, reference_sha, forced)
        return publish(episode, manifest, LOCAL, reference, settings, rows)
    reason = current.get("fallbackReason") if pinned == LOCAL else None
    if pinned != LOCAL:
        try:
            client = FishGateway(runtime, reference, transcript, token=stored_credential(runtime),
                                 log_path=episode / "qa/fish-gateway.jsonl")
            speed = DEFAULT_GATEWAY_SPEED
            if route == LEGACY_ROUTE:
                speed = float(content.get("TTS_GATEWAY_SPEED") or LEGACY_GATEWAY_SPEED)
                if pinned == FISH and chunk_ids:
                    speed = current["chunks"][0]["gatewaySpeed"]
            units, _ = script_facts(content)
            rows, trials = select_gateway(episode, client, manifest, reference_sha, units, target(content),
                                          forced, nonce, speed, recalibrate=False)
        except GatewayUnavailable as exc:
            reason = str(exc)
        else:
            return publish(episode, manifest, FISH, reference, SETTINGS, rows, trials=trials)
    print("WARNING entire narration will use local VoxCPM2. Review voice, direction and pace.", flush=True)
    print(f"PHASE local-fallback {reason or 'existing local narration'}", flush=True)
    rows, settings = local_pass(episode, runtime, reference, manifest, reference_sha, forced)
    return publish(episode, manifest, LOCAL, reference, settings, rows,
                   reason=reason or "existing local narration")


def receipt_errors(episode, content, manifest, record):
    from voice_profiles import profile_for_content
    errors = []
    engine = record.get("engine")
    route = content.get("TTS_ROUTING_POLICY")
    voice = profile_for_content(content)
    reference = PROJECT_DIR / voice["assets"]["reference"]["path"]
    expected_ref = voice["assets"]["reference"]["sha256"].lower()
    cloning_mode = record.get("cloningMode")
    valid_cloning = (
        cloning_mode == "manual-tag-reference"
        if engine == FISH
        else cloning_mode in ("official-ultimate-clone", "official-controllable-reference")
    )
    expected_transcript = (PROJECT_DIR / voice["assets"]["transcript"]["path"]).read_text(encoding="utf-8-sig").strip()
    if (record.get("status") != "completed" or record.get("routingPolicy") != route
            or manifest.get("fishSelection") != content.get("TTS_FISH_SELECTION")
            or manifest.get("routingPolicy") != route
            or manifest.get("paceTarget") != target(content)
            or engine not in (FISH, LOCAL)
            or not valid_cloning
            or record.get("voiceId") != manifest.get("voiceId")
            or record.get("voiceId") != voice["voiceId"] or record.get("referenceSha256") != expected_ref
            or Path(record.get("referenceAudio", "")).resolve() != reference.resolve()
            or sha(reference.read_bytes()) != expected_ref or record.get("manifestSha256") != signature(manifest)):
        errors.append("Routed generation receipt differs from the locked voice, manifest or backend.")
    try:
        plan = read_plan(episode, content, manifest)
    except (KeyError, OSError, TypeError, ValueError) as error:
        errors.append(str(error))
        return errors
    rows = record.get("chunks") or []
    settings = record.get("settings") or {}
    if engine == FISH and settings != SETTINGS:
        errors.append("Fish receipt must record the manual-tag Drama 3 request settings.")
    if route in takes.LOCAL_PRESETS:
        if (engine != LOCAL or cloning_mode != "official-ultimate-clone" or record.get("fallbackReason")
                or record.get("gatewayCalibration") or settings != takes.settings(
                    read_json(PROJECT_DIR / "runtime.paths.json"), route)):
            errors.append("Local narration requires the fixed local worker, model and both voice samples.")
    elif engine == LOCAL and (any(settings.get(k) != v for k, v in LOCAL_SETTINGS.items()) or not record.get("fallbackReason")):
        errors.append("Local fallback must record the locked reference-only parameters and routing reason.")
    if [r.get("chunkId") for r in rows] != [c["chunkId"] for c in manifest["chunks"]]:
        return errors + ["Routed generation does not cover all locked groups in order."]
    gateway_speeds = set()
    for row, chunk, directions in zip(rows, manifest["chunks"], plan):
        chunk_id = chunk["chunkId"]
        if (any(chunk.get(field) != value for field, value in directions.items())
                or row.get("engine") != engine or row.get("referenceSha256") != expected_ref
                or row.get("textSha256") != sha(chunk["text"].encode())
                or row.get("sentenceIndexes") != chunk["sentenceIndexes"]):
            errors.append(f"{chunk_id}: stale or mixed TTS inputs.")
        if engine==FISH and manifest.get("fishSelection") and row.get("selectionPolicy")!=manifest["fishSelection"]:
            errors.append(f"{chunk_id}: Fish candidate selection missing.")
        if engine == FISH and fish_delivery.applies(content):
            delivery = row.get('delivery') or {}
            if not delivery.get('full') or delivery.get('issues') != []:
                errors.append(f"{chunk_id}: missing or rejected Fish delivery match.")
        speed = row.get("gatewaySpeed") if engine == FISH else 1.0
        audio = raw_directory(episode) / f"{chunk_id}.wav"
        try:
            pcm = audio.read_bytes()
            sample_rate, seconds = clip_facts(pcm)
            check = row.get("rateCheck") or {}
            pace = len(UNITS.findall(chunk["text"])) / seconds
            if (row.get("outputSha256") != sha(pcm) or check.get("status") != "passed"
                    or row.get("sampleRate") != sample_rate or abs(seconds-row["durationSec"]) > .0001
                    or not math.isclose(pace, check.get("unitsPerSecond", 0))
                    or (check.get("minUnitsPerSecond"), check.get("maxUnitsPerSecond")) != ((3, 9) if engine == FISH else (2.5, 9))
                    or not check["minUnitsPerSecond"] <= pace <= check["maxUnitsPerSecond"]
                    or row.get("generationSignature") != chunk_signature(
                        chunk, engine, expected_ref, settings, speed, route=route)):
                raise ValueError("mismatched audio, duration or generation signature")
        except (OSError, ValueError, KeyError, TypeError, EOFError, wave.Error) as exc:
            errors.append(f"{chunk_id}: invalid routed PCM evidence ({exc}).")
        if engine == FISH:
            if type(speed) not in (float, int) or not .5 <= speed <= 2 or row.get("sampleRate") != 44100:
                errors.append(f"{chunk_id}: missing gateway speed or 44.1 kHz output evidence.")
            else:
                gateway_speeds.add(speed)
        elif engine == LOCAL:
            params = row.get("parameters") or {}
            prompt = Path(params.get("reference_wav_path", ""))
            if route in takes.LOCAL_PRESETS:
                if (params != dict(takes.inputs(route), text=chunk["text"])
                        or row.get("actualSeed") != 42 or row.get("sampleRate") != 48000
                        or (route == takes.MAGIC_B and row.get("boundaryMs") != chunk["boundaryMs"])
                        or row.get("preset") != route or row.get("settings") != settings
                        or row.get("promptSha256") != settings.get("promptSha256")):
                    errors.append(f"{chunk_id}: local local narration parameters or prompt mismatch.")
            elif cloning_mode == "official-ultimate-clone":
                prompt_wav = Path(params.get("prompt_wav_path", ""))
                if (params.get("text") != chunk["text"]
                        or any(params.get(k) != v for k, v in LOCAL_SETTINGS.items())
                        or params.get("prompt_text") != expected_transcript
                        or row.get("actualSeed") != 42
                        or not prompt.is_file() or not prompt_wav.is_file()
                        or prompt.resolve() != prompt_wav.resolve()
                        or row.get("promptSha256") != sha(prompt.read_bytes())):
                    errors.append(f"{chunk_id}: local take does not prove official ultimate cloning.")
            else:
                expected_instruction = format_voxcpm_control(
                    chunk["localInstruction"],
                    pace_target=manifest.get("paceTarget", 5.8),
                    voice_id=manifest.get("voiceId"),
                )
                allowed_texts = {
                    f"({chunk['localInstruction']}){chunk['text']}",
                    f"({expected_instruction}){chunk['text']}",
                }
                if (params.get("text") not in allowed_texts
                        or any(params.get(k) != v for k, v in LOCAL_SETTINGS.items())
                        or {"prompt_wav_path", "prompt_text"} & params.keys() or row.get("actualSeed") != 42
                        or not prompt.is_file() or row.get("promptSha256") != sha(prompt.read_bytes())):
                    errors.append(f"{chunk_id}: local take does not prove official controllable cloning.")
    if engine == FISH and len(gateway_speeds) != 1:
        errors.append("Gateway narration must use one uniform speed for the entire track.")
    if engine == FISH and route == ROUTE and gateway_speeds != {DEFAULT_GATEWAY_SPEED}:
        errors.append(f"Fish 网关生成回执必须记录固定倍率 {DEFAULT_GATEWAY_SPEED}x。")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    parser.add_argument("--voice")
    parser.add_argument("--chunk-id", action="append", default=[])
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.voice and args.chunk_id:
        parser.error("Voice selection applies to the whole narration.")
    episode = resolve_episode_dir(None, args.date)
    from activate_local_tts import activate
    from audio_defaults import validate_current_contract
    from episode_content import load_namespace
    from voice_profiles import profile_for_content, validate_assets, validate_content
    with exclusive_run(episode / "qa/audio-pipeline.lock"):
        activate(episode, args.voice)
        content = load_namespace(episode / "script/content.py")
        validate_current_contract(content, args.date)
        profile = profile_for_content(content)
        errors = validate_assets(profile) + validate_content(profile, content)
        if errors:
            raise SystemExit("\n".join(errors))
        runtime = read_json(PROJECT_DIR / "runtime.paths.json")
        subprocess.run([sys.executable, "-X", "utf8", str(PROJECT_DIR / "scripts/prepare_tts_chunks.py"),
                        "--date", args.date], check=True)
        if enabled(content):
            generate(episode, runtime, content, profile, chunk_ids=args.chunk_id, force=args.force)
        else:
            reference = PROJECT_DIR / profile["assets"]["reference"]["path"]
            options = [arg for name in args.chunk_id for arg in ("--chunk-id", name)]
            subprocess.run([runtime["ttsPython"], "-B", "-u", "-X", "utf8", runtime["ttsGenerator"],
                            "--episode-dir", str(episode), "--preset", profile.get("ttsPreset", "video-v2"),
                            "--model", runtime["ttsModel"], "--ref-audio", str(reference),
                            *options, *(["--force"] if args.force else [])],
                           check=True, env={**os.environ, "VOXCPM_TTS_CONFIG": runtime["ttsConfig"]})


if __name__ == "__main__":
    main()
