"""Resumable downstream audio pipeline. No TTS generation or review fabrication."""
from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from episode_paths import PROJECT_DIR, resolve_episode_dir


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def digest(path, ignore_alignment=False):
    """Alignment appends a field to post-processing's analysis; ignore just that field."""
    path = Path(path)
    if not path.is_file():
        return None
    if ignore_alignment and path.name == "audio_analysis.json":
        data = read_json(path)
        data.pop("alignment", None)
        return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def snapshot(paths, ignore_alignment=False):
    result = {}
    for value in paths:
        path = Path(value)
        if path.is_dir():
            result[str(path)] = "directory"
            result.update({str(p): digest(p, ignore_alignment) for p in sorted(path.rglob("*")) if p.is_file()})
        else:
            result[str(path)] = digest(path, ignore_alignment)
    return result


@dataclass
class Stage:
    name: str
    command: list[str]
    inputs: list[Path]
    outputs: list[Path]
    passed_reports: tuple[Path, ...] = ()
    parameters: dict = field(default_factory=dict)


def stage_inputs(stage):
    values = snapshot(stage.inputs)
    parameters = dict(stage.parameters)
    live_content = parameters.pop('@audioContentFile', None)
    if live_content:
        from episode_content import load_namespace
        current = load_namespace(Path(live_content))
        parameters['liveAudioSettings'] = audio_configuration(current)
        review = Path(live_content).parents[1] / current.get('NARRATION_REVIEW_FILE','data/narration_review.json')
        from spoken_aliases import effective_spoken_alias_pairs
        parameters['liveSpokenAliases'] = effective_spoken_alias_pairs(current, read_json(review)) if review.is_file() else None
    values['@parameters'] = hashlib.sha256(json.dumps(parameters, sort_keys=True,
        ensure_ascii=False).encode('utf-8')).hexdigest()
    return values


def audio_configuration(namespace):
    return {k:v for k,v in namespace.items() if
        k.startswith(('AUDIO_', 'VOICE_', 'PAUSE_', 'LOUDNESS_', 'ALIGNMENT_', 'TTS_'))
        or k in ('NARRATION_SENTENCES', 'NARRATION_REVIEW_FILE', 'BOUNDARY_FILE')}


def local_dependencies(entry, root):
    """Fingerprint the command's transitive local Python imports, including lazy imports."""
    pending, found = [Path(entry)], set()
    while pending:
        path = pending.pop()
        if path in found or not path.is_file():
            continue
        found.add(path)
        tree = ast.parse(path.read_text(encoding='utf-8-sig'))
        for node in ast.walk(tree):
            names = ([n.name for n in node.names] if isinstance(node, ast.Import) else
                     [node.module or ''] if isinstance(node, ast.ImportFrom) else [])
            for name in names:
                relative = Path(*name.split('.'))
                for folder in (path.parent, root / 'scripts', root / 'tools'):
                    candidate = (folder / relative).with_suffix('.py')
                    if candidate.is_file():
                        pending.append(candidate)
                        break
    return sorted(found)


def outputs_valid(stage):
    if any(not p.exists() or (p.is_file() and not p.stat().st_size) for p in stage.outputs):
        return False
    try:
        return all(read_json(p).get("status") == "passed" and not read_json(p).get("errors")
                   for p in stage.passed_reports)
    except (OSError, ValueError, AttributeError):
        return False


def can_reuse(stage, record):
    # Editorial evidence may include arbitrary source files; revalidate the
    # inexpensive preflight rather than trusting an incomplete dependency list.
    if stage.name == "preflight":
        return False
    return (record.get("status") == "completed"
            and record.get("command") == stage.command
            and record.get("inputs") == stage_inputs(stage)
            and record.get("outputs") == snapshot(stage.outputs, stage.name == "postprocess")
            and outputs_valid(stage))


@contextmanager
def exclusive_run(path):
    """OS lock releases on crash; the persistent lock file itself is harmless."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        stream.seek(0, 2)
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("Another audio pipeline is running for this episode; inspect its log instead of starting a second writer.") from exc
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def execute(command, log_path, cwd):
    if len(command)>4 and Path(command[4]).name in ('align_voiceover.py','check_qwen_voice_identity.py','check_qwen_voice_continuity.py'):
        from tts_engine import gpu_stage
        with gpu_stage(read_json(cwd/'runtime.paths.json'), 'video-v2 '+Path(command[4]).stem):
            return _execute_unlocked(command, log_path, cwd)
    return _execute_unlocked(command, log_path, cwd)


def _execute_unlocked(command, log_path, cwd):
    # Raw subprocess output is saved directly: shell formatting cannot hide fields.
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    env["NUMBA_CACHE_DIR"] = str(cwd / ".cache" / "numba")
    with log_path.open("ab") as stream:
        stream.write(("\n" + json.dumps({"startedAt": datetime.now().astimezone().isoformat(),
                                      "command": command}, ensure_ascii=False) + "\n").encode())
        stream.flush()
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT)
        try:
            while True:
                try:
                    return process.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    print(f"RUNNING pid={process.pid} log={log_path}", flush=True)
        except BaseException:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
            else:
                process.terminate()
            process.wait()
            raise


def record_listening_tasks(episode, state, state_path):
    # Preserve this queue even when the later visual timeline or caption build fails.
    coverage = episode / 'data/alignment_coverage.json'
    if not coverage.is_file():
        return
    windows = read_json(coverage).get('listenWindows', [])
    state['pronunciationReview'] = windows
    atomic_json(state_path, state)
    if windows:
        print(f'PRONUNCIATION REVIEW ({len(windows)}): {coverage}', flush=True)
        for item in windows[:8]:
            print(f"  {item.get('startMs')}-{item.get('endMs')} ms  {item.get('context', '')}", flush=True)
    import media_review
    if (episode / media_review.SCOPE).is_file():
        from episode_content import load_namespace
        content = load_namespace(episode/'script/content.py')
        plan = media_review.prepare(episode, content, 'audio')
        print(f"本期旁白 {plan['read']}。实听全轨及清单，单独填写 {plan['report']}。", flush=True)


def run_stages(stages, episode, cwd, executor=execute):
    state_path = episode / "qa/audio_pipeline.json"
    try:
        state = read_json(state_path)
    except (OSError, ValueError):
        state = {"version": 1, "stages": {}}
    if not isinstance(state, dict) or not isinstance(state.get("stages"), dict):
        state = {"version": 1, "stages": {}}
    logs = episode / "qa/audio-pipeline-logs"
    logs.mkdir(parents=True, exist_ok=True)
    for stage in stages:
        record = state["stages"].get(stage.name, {})
        if can_reuse(stage, record):
            print(f"REUSE {stage.name}: inputs and outputs unchanged", flush=True)
            if stage.name == 'alignment':
                record_listening_tasks(episode, state, state_path)
            continue
        if stage.name in ('postprocess', 'alignment'):
            state.pop('pronunciationReview', None)
        log_path = logs / f"{stage.name}.log"
        record = {"status": "running", "command": stage.command, "inputs": stage_inputs(stage),
                  "log": str(log_path), "startedAt": datetime.now().astimezone().isoformat()}
        state["stages"][stage.name] = record
        state.update(status="running", currentStage=stage.name)
        atomic_json(state_path, state)
        print(f"RUN {stage.name} log={log_path}", flush=True)
        started = time.perf_counter()
        try:
            code = executor(stage.command, log_path, cwd)
            if code != 0:
                raise RuntimeError(f"exit code {code}")
            if not outputs_valid(stage):
                raise RuntimeError("command exited successfully but required outputs/reports are absent or failed")
            if stage.name == 'alignment':
                record_listening_tasks(episode, state, state_path)
            if record["inputs"] != stage_inputs(stage):
                raise RuntimeError("inputs changed during execution; rerun after the other writer stops")
        except BaseException as exc:
            record.update(status="failed", error=str(exc), elapsedSeconds=round(time.perf_counter()-started, 3))
            state.update(status="incomplete", currentStage=stage.name,
                         nextAction="Repair the concrete error in the stage log, then rerun voiceover:resume; do not ask the user to listen or mark QA passed.")
            atomic_json(state_path, state)
            raise RuntimeError(f"Audio pipeline stopped at {stage.name}: {exc}. Log: {log_path}") from exc
        record.update(status="completed", outputs=snapshot(stage.outputs, stage.name == "postprocess"),
                      completedAt=datetime.now().astimezone().isoformat(), elapsedSeconds=round(time.perf_counter()-started, 3))
        atomic_json(state_path, state)
    state.update(status="completed", currentStage=None,
                 nextAction="Continue evidence/visual production and real render review. This is not a release approval.")
    prosody = episode / "qa/voice-prosody.json"
    if any(stage.name == "prosody" for stage in stages):
        flagged = read_json(prosody).get("flaggedOnsets", [])
        state["prosodyReview"] = [item["chunkId"] for item in flagged]
        if flagged:
            state["nextAction"] = "Review the flagged onset and the adjacent sentences in qa/voice-prosody.json, then continue visual production."
            print("PROSODY REVIEW:", ", ".join(state["prosodyReview"]), str(prosody), flush=True)
    if state.get('pronunciationReview'):
        state["nextAction"] = ("Listen to pronunciationReview windows and the opening against the locked script. "
                               "Repair confirmed misreads before continuing. " + state["nextAction"])
    if (episode/'data/review_scope.json').is_file():
        state['nextAction'] = f"pnpm review:prepare --date {episode.name} · 实听本期全轨、窗口与接缝。 " + state['nextAction']
    atomic_json(state_path, state)
    print("AUDIO PIPELINE COMPLETE: objective QA and captions passed; subjective listening is not certified.")
    return state


def build_stages(episode, runtime, profile, content=None):
    root = PROJECT_DIR
    workflow = os.environ.get("AI_PYTHON") or runtime["workflowPython"]
    speaker_python = runtime.get("speakerEvaluationPython", runtime.get("qwenPython"))
    date = episode.name
    def py(script, *args, heavy=False):
        return [speaker_python if heavy else workflow, "-X", "utf8", "-u", str(root / script), *map(str, args)]
    def command(name):
        return py("scripts/" + name + ".py", "--date", date)
    common = [root / "runtime.paths.json", Path(__file__)]
    if runtime.get('ttsEngine') == 'voxcpm2-local':
        shared = Path(runtime['ttsConfig']).parent
        common += [root/'scripts/audio_parameter_lock.py',root/'tools/voice_continuity_decision.py',
                   shared/'parameter_policy.py',shared/'parameter-lock.json']
    assets = {k: root / v["path"] for k, v in profile["assets"].items()}
    raw = episode / "input/raw_voice_chunks"
    processed = episode / "input/processed_voice_chunks"
    chunks = episode / "input/tts_chunks.json"
    audio = episode / "public/voiceover/final_voice.mp3"
    analysis = episode / "data/audio_analysis.json"
    boundary = episode / "public/voiceover/final_voice-boundaries.json"
    identity = episode / "data/voice_identity.json"
    continuity = episode / "data/voice_continuity.json"
    base_voice = ["--episode-date", date, "--variant", profile["voiceId"], "--model", runtime.get("speakerEvaluationModel", runtime.get("qwenModel")),
                  "--reference-audio", assets["reference"], "--audition-audio", assets["audition"],
                  "--negative-reference-audio", assets["negative"], "--final-audio", audio]
    timeline = command("build_timeline")
    # build_timeline reads the duration from the current analysis (never estimate).
    timeline += ["--duration-from-analysis"]
    timeline_outputs = [episode / folder / name for folder in ("public", "data")
                        for name in ("captions.json", "cue.json", "sources.json", "topic.json")]
    if int((content or {}).get("EVIDENCE_POLICY_VERSION", 0)) >= 5:
        timeline_outputs += [episode / "data/timeline_build.json", episode / "qa/visual-plan-audit.json"]
    if (content or {}).get('READING_DIRECTOR_VERSION') == 1:
        timeline_outputs.append(episode/'qa/reading-director.json')
    from source_inserts import PLAN, RECEIPT, PROGRAM, insert_dependencies
    if (episode/PLAN).is_file():
        timeline_outputs += [episode/RECEIPT, episode/'public'/PROGRAM]
    # Audio stages use the audio settings, not visual/title edits in content.py.
    namespace = content or {}
    from topic_soundtrack import enabled as soundtrack_enabled, outputs as soundtrack_outputs, dependencies as soundtrack_dependencies
    if soundtrack_enabled(namespace):
        timeline_outputs += soundtrack_outputs(episode)
    audio_settings = audio_configuration(namespace)
    audio_settings['@audioContentFile'] = str(episode / 'script/content.py')
    review_path = episode / namespace.get('NARRATION_REVIEW_FILE', 'data/narration_review.json')
    if review_path.is_file():
        from spoken_aliases import effective_spoken_alias_pairs
        audio_settings['spokenAliasPairs'] = effective_spoken_alias_pairs(namespace, read_json(review_path))
    repair_plan = episode / "input/tts_repair_plan.json"
    if repair_plan.is_file():
        common += [repair_plan]
    from audio_quality import generation_record_path
    from tts_direction import PLAN, enabled as directed
    generation = generation_record_path(episode, namespace)
    synthesis_engine = namespace.get("TTS_ENGINE", "qwen3-tts-full-icl")
    if directed(namespace):
        common += [episode / PLAN]
        synthesis_engine = read_json(generation)["engine"] if generation.is_file() else "routing-pending"
    raw_inputs = sorted(raw.glob('*.wav')) + [generation]
    def stage(name, cmd, inputs, outputs, reports=()):
        deps = common + local_dependencies(cmd[4], root) + inputs
        params = {}
        if name in ('postprocess', 'alignment', 'continuity', 'audio-quality'):
            params = audio_settings
        if name in ('identity', 'continuity'):
            deps += [assets[k] for k in ('reference', 'audition', 'negative')]
        if name == 'postprocess':
            deps += [Path(runtime['ttsConfig']), Path(runtime['ttsConfig']).with_name('acronym_flow.py')]
        if name in ('preflight', 'timeline', 'captions'):
            deps += [episode / 'script/content.py', review_path]
        if name == 'audio-quality':
            deps += [review_path, episode / 'data/alignment_coverage.json',
                     episode / 'data/narration_lock.json']
        if name in ('timeline', 'captions', 'audio-quality'):
            deps += insert_dependencies(episode)
        if name in ('timeline', 'captions') and soundtrack_enabled(namespace):
            deps += soundtrack_dependencies(episode)
        from topic_image_motion import enabled as image_motion_enabled, CONFIG as IMAGE_MOTION_CONFIG
        if name in ('timeline','captions') and image_motion_enabled(namespace,episode):
            deps += [root/IMAGE_MOTION_CONFIG]
        if name in ('timeline','captions'):
            from story_beats import PLAN as BEATS, input_files as beat_files
            deps += [root/'references/media-stage.json', episode/BEATS, episode/'data/account_motion_policy.json',
                     *beat_files(episode, include_catalog=True)]
            if namespace.get('READING_DIRECTOR_VERSION') == 1:
                deps.append(root/'scripts/studio_design.py')
                deps += [root/'references/phone-crop-safety.json', root/'scripts/reading_director.py', root/'scripts/reading_effects.py', root/'scripts/chart_panels.py']
            from account_motion import entries
            for _, media, _, _ in entries(namespace.get('CUE_DEFS') or []):
                for receipt in (media.get('captureReceiptFile'), (media.get('userScreenshot') or {}).get('layoutReceiptFile')):
                    if receipt:
                        path = (episode/receipt).resolve()
                        if path.is_relative_to(episode.resolve()):
                            deps.append(path)
            if soundtrack_enabled(namespace):
                from story_sounds import ACTION_SOUNDS, asset_files
                deps += asset_files(ACTION_SOUNDS.values())
                if namespace.get('READING_DIRECTOR_VERSION') == 1:
                    from story_sounds import EDITORIAL_SOUNDS
                    deps += asset_files(EDITORIAL_SOUNDS.values())
        return Stage(name, cmd, sorted(set(deps)), outputs, reports, params)
    stages = [
        stage("preflight", command("audio_pipeline_preflight"), [chunks] + raw_inputs,
              [episode / "qa/audio-preflight.json"], (episode / "qa/audio-preflight.json",)),
        stage("postprocess", command("process_voiceover"), [chunks] + raw_inputs,
              [audio, analysis, processed, episode / "public/voiceover/final_voice-chunk-boundaries.json"]),
        stage("identity", py("tools/check_qwen_voice_identity.py", *base_voice, "--output", identity, "--synthesis-engine", synthesis_engine, heavy=True),
              [audio], [identity], (identity,)),
        stage("alignment", command("align_voiceover") +
              (["--model", str(namespace["ALIGNMENT_MODEL"])] if namespace.get("ALIGNMENT_MODEL") else []),
              [audio],
              [boundary, episode / "data/alignment_coverage.json", analysis], (episode / "data/alignment_coverage.json",)),
    ]
    opening_enabled = int(namespace.get('AUDIO_QA_POLICY_VERSION', 1)) >= 4
    prosody = episode / "qa/voice-prosody.json"
    if namespace.get('TTS_ENGINE') == 'voxcpm2-local':
        from narration_pace import opening_sentence_count
        opening_args = ["--audio", audio, "--boundary", boundary, "--opening-sentence-count",
                        str(opening_sentence_count(namespace['NARRATION_SENTENCES']))] if opening_enabled else []
        stages.append(stage("prosody",
            py("tools/check_voice_prosody.py", "--chunks", chunks, "--raw-dir", raw,
               "--analysis", analysis, "--output", prosody, *opening_args, heavy=True),
            [analysis, chunks, *raw_inputs, *([audio, boundary] if opening_enabled else [])], [prosody]))
    return stages + [
        stage("continuity", py("tools/check_qwen_voice_continuity.py", *base_voice, "--raw-dir", raw,
                               "--processed-dir", processed, "--audio-analysis", analysis, "--output", continuity,
                               "--continuity-policy", namespace.get("VOICE_CONTINUITY_POLICY", "legacy"),
                               "--synthesis-engine", synthesis_engine,
                               *(["--accepted-deviations", str(episode / "data/audio_identity_deviation.json")]
                                 if (episode / "data/audio_identity_deviation.json").is_file() else []),
                               heavy=True),
              [audio, processed, analysis] + raw_inputs, [continuity], (continuity,)),
        stage("timeline", timeline, [audio, boundary, analysis, episode / "public/assets"], timeline_outputs),
        stage("captions", command("generate_captions"), timeline_outputs, []),
        stage("audio-quality", command("audio_quality"), [audio, boundary, analysis, chunks, *raw_inputs, identity, continuity,
               episode / "data/audio_listen_review.json", *([prosody] if opening_enabled else [])],
              [episode / "data/audio_quality.json"], (episode / "data/audio_quality.json",)),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    episode = resolve_episode_dir(None, args.date)
    if not episode.is_dir():
        raise SystemExit(f"Episode does not exist: {episode}")
    runtime = read_json(PROJECT_DIR / "runtime.paths.json")
    from episode_content import load_namespace
    from voice_profiles import profile_for_content, validate_assets, validate_content
    content = load_namespace(episode / "script/content.py")
    from audio_defaults import validate_current_contract
    validate_current_contract(content, args.date)
    profile = profile_for_content(content)
    errors = validate_assets(profile) + validate_content(profile, content)
    if errors:
        raise SystemExit("\n".join(errors))
    with exclusive_run(episode / "qa/audio-pipeline.lock"):
        run_stages(build_stages(episode, runtime, profile, content), episode, PROJECT_DIR)


if __name__ == "__main__":
    main()
