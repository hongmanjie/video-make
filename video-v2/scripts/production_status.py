"""Read-only inventory. Files, reported QA and current hash bindings are distinct."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from episode_paths import PROJECT_DIR, resolve_episode_dir


def sha(path):
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def artifact(episode, relative):
    path = episode / relative
    return {"path": str(path), "exists": path.is_file(), "bytes": path.stat().st_size if path.is_file() else 0,
            "sha256": sha(path)}


def report(episode, relative, audio_hash=None):
    path = episode / relative
    if not path.is_file():
        return {"state": "missing", "path": str(path)}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("Expected JSON object")
        result = {"state": "present", "reportedStatus": data.get("status"), "errors": data.get("errors", [])}
        bound = data.get("files", {}).get("finalSha256") or data.get("audioSha256")
        if bound:
            result["matchesCurrentAudio"] = bool(audio_hash and bound.upper() == audio_hash)
        if "dependencies" in data:
            stale = []
            for relative_dep, expected in data["dependencies"].items():
                dependency = (episode / relative_dep).resolve()
                if not dependency.is_relative_to(episode.resolve()) or sha(dependency) != str(expected).upper():
                    stale.append(relative_dep)
            validator = data.get("validatorSha256")
            if validator:
                from audio_quality import validator_matches
                from tts_direction import RECEIPT
                directed = f"input/raw_voice_chunks/{RECEIPT}" in data["dependencies"]
                from media_review import SCOPE
                if not validator_matches(validator, directed=directed, current_media=(episode/SCOPE).exists()):
                    stale.append("scripts/audio_quality.py")
            result["staleDependencies"] = stale
        return result
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        return {"state": "invalid", "error": str(exc)}


def status(episode, *, include_video_inventory=True):
    paths = ["public/voiceover/final_voice.mp3", "public/voiceover/final_voice-boundaries.json",
             "public/captions.json", "public/cue.json", "public/topic.json"]
    artifacts = {path: artifact(episode, path) for path in paths}
    audio_hash = artifacts[paths[0]]["sha256"]
    reports = {name: report(episode, f"data/{name}.json", audio_hash)
               for name in ("voice_identity", "voice_continuity", "alignment_coverage", "audio_quality", "audio_listen_review")}
    reports["visual_review"] = report(episode, "qa/visual_review.json")
    compact=episode.name.replace('-','')
    final_video=episode/'output'/f'final-ai-topic-{compact}.mp4'
    from episode_content import load_namespace
    content_path = episode/'script/content.py'
    try:
        content = load_namespace(content_path) if content_path.is_file() else {}
    except (ValueError, OSError, SyntaxError, NameError):
        content = {}
    generation_issues=[]
    synthesis_route = None
    try:
        manifest=json.loads((episode/'input/tts_chunks.json').read_text(encoding='utf-8-sig'))
        from audio_quality import generation_record_path
        generated=json.loads(generation_record_path(episode,content).read_text(encoding='utf-8-sig'))
        if generated.get('routingPolicy'):
            synthesis_route = {key: generated.get(key) for key in ('engine','voiceId','fallbackReason','gatewayCalibration')}
        records={str(r['chunkId']):r for r in generated.get('chunks',[])}
        for chunk in manifest.get('chunks',[]):
            cid=str(chunk['chunkId']);record=records.get(cid,{})
            if (record.get('rateCheck',{}).get('status')!='passed' or
                str(record.get('outputSha256','')).upper()!=sha(episode/'input/raw_voice_chunks'/f'{cid}.wav') or
                record.get('textSha256')!=hashlib.sha256(str(chunk['text']).encode()).hexdigest()):
                generation_issues.append(cid)
    except (OSError,ValueError,KeyError,TypeError):
        generation_issues.append('missing-or-invalid-generation-record')
    missing = [p for p, value in artifacts.items() if not value["exists"]]
    incomplete = [name for name in ("voice_identity", "voice_continuity", "alignment_coverage", "audio_quality")
                  if reports[name].get("reportedStatus") != "passed" or reports[name].get("errors")
                  or reports[name].get("matchesCurrentAudio") is False or reports[name].get("staleDependencies")]
    if generation_issues:
        next_action = "Resume/repair the listed raw chunks with generate_voiceover.ps1 after the script is approved; valid version-4 chunks are reused."
    elif missing or incomplete:
        next_action = f"powershell -ExecutionPolicy Bypass -File scripts/voiceover_downstream.ps1 -Date {episode.name}"
    elif final_video.is_file():
        next_action = "A final MP4 already exists. Check its current review/bindings and Finalize; do not rerender unchanged media merely because a pipeline command completed."
    else:
        next_action = "Continue visual/evidence checks, render, then review the actual current MP4 and Finalize."
    try:
        pipeline_data=json.loads((episode/'qa/audio_pipeline.json').read_text(encoding='utf-8-sig'))
        stage_timings={name:{k:item.get(k) for k in ('status','elapsedSeconds','startedAt','completedAt')}
                       for name,item in pipeline_data.get('stages',{}).items()}
    except (OSError,ValueError,AttributeError):
        stage_timings={}
    from media_review import enabled, review_status
    review = {}
    if enabled(episode, content):
        info = review_status(episode, content)
        review['mediaReview'] = info
        if info.get('nextAction') and not generation_issues and artifacts[paths[0]]['exists']:
            if not incomplete and (info.get('audio') == 'pending' or final_video.is_file()):
                next_action = info['nextAction']
    return {**review, "episode": str(episode), "mode": "read-only-inventory-not-release-validation",
            "artifacts": artifacts, "reports": reports, "missingArtifacts": missing,
            "incompleteAudioChecks": incomplete,"incompleteGenerationChunks":generation_issues,
            **({"synthesisRoute": synthesis_route} if synthesis_route else {}),
            **({"videos": [artifact(episode, p.relative_to(episode).as_posix()) for p in sorted((episode / "output").glob("*.mp4"))]}
               if include_video_inventory else {}),
            "pipeline": report(episode, "qa/audio_pipeline.json"), "stageTimings":stage_timings, "nextAction": next_action,
            "note": "A file or reported passed value alone is not proof of listening, viewing or release readiness. Check the current audio and video inputs independently."}


def probe_runtime(runtime):
    results = {}
    executables = {
        "workflowPython": runtime.get("workflowPython"),
        "ttsPython": runtime.get("ttsPython") or runtime.get("qwenPython"),
        "speakerEvaluationPython": runtime.get("speakerEvaluationPython") or runtime.get("qwenPython"),
    }
    for key, executable in executables.items():
        if not executable or not Path(executable).is_file():
            results[key] = {"status": "failed", "error": f"Missing configured interpreter for {key}: {executable or '(unset)'}"}
            continue
        try:
            process = subprocess.run([str(executable), "-X", "utf8", "-c",
                "import json,sys;print(json.dumps({'marker':'视频制作 UTF-8 probe','executable':sys.executable},ensure_ascii=False))"],
                capture_output=True, timeout=20, encoding="utf-8", errors="replace")
            payload = json.loads(process.stdout)
            results[key] = {"status": "passed" if process.returncode == 0 and payload.get("marker") == "视频制作 UTF-8 probe" else "failed",
                            "exitCode": process.returncode, "result": payload, "stderr": process.stderr[-2000:]}
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            results[key] = {"status": "failed", "error": str(exc)}
    return results


def concise_status(episode, detail):
    """A compact read-only route map; no new approval or generated QA."""
    from datetime import datetime
    def read_optional(relative):
        try:
            return json.loads((episode / relative).read_text(encoding='utf-8-sig'))
        except (OSError, ValueError):
            return {}
    from episode_content import load_namespace
    content_file=episode/'script/content.py'
    content=load_namespace(content_file) if content_file.is_file() else {}
    engine=content.get('TTS_ENGINE','')
    from topic_motion_search import check_search
    motion_errors = check_search(episode, content)
    startup = {} if engine.startswith(('indextts','gpt-sovits','voxcpm2')) else read_optional('input/raw_voice_chunks/qwen-startup.json')
    tts_seconds = None
    if startup.get('status') == 'completed' and startup.get('startedAt') and startup.get('completedAt'):
        tts_seconds = (datetime.fromisoformat(startup['completedAt']) - datetime.fromisoformat(startup['startedAt'])).total_seconds()
    stage_seconds = {}
    for name, item in detail.get('stageTimings', {}).items():
        value = item.get('elapsedSeconds')
        if value is None and item.get('startedAt') and item.get('completedAt'):
            value = (datetime.fromisoformat(item['completedAt']) - datetime.fromisoformat(item['startedAt'])).total_seconds()
        if value is not None:
            stage_seconds[name] = round(value, 3)
    render = read_optional('qa/render_pipeline.json')
    release = read_optional('qa/release-final.json')
    from release_binding import final_bindings
    current_release = (release.get('status') == 'passed'
                       and bool(release.get('facts', {}).get('artifactBindings'))
                       and release['facts']['artifactBindings'] == final_bindings(episode))
    return {'episodeDate': episode.name, 'mode': 'read-only-summary',
            **({'mediaReview': detail['mediaReview']} if 'mediaReview' in detail else {}),
            'topicMotionSearch': {'status': 'failed' if motion_errors else 'checked' if content.get('MOTION_SEARCH_POLICY') else 'legacy-policy',
                                  'errors': motion_errors},
            'generationIssues': detail['incompleteGenerationChunks'],
            **({'synthesisRoute': detail['synthesisRoute']} if detail.get('synthesisRoute') else {}),
            'missingArtifacts': detail['missingArtifacts'], 'incompleteAudioChecks': detail['incompleteAudioChecks'],
            'currentReleaseBinding': 'passed-and-current' if current_release else 'not-validated-current',
            'recordedMachineSeconds': {'tts': tts_seconds, 'audioStages': stage_seconds,
                'audioStagesTotal': round(sum(stage_seconds.values()), 3),
                'renderArtifacts': {k: {'status': v.get('status'), 'seconds': v.get('seconds')}
                                    for k, v in render.get('artifacts', {}).items()}},
            'nextAction': 'Use pnpm media:scout for supplemental leads and log inspected sources in visual_story_plan before drafting or TTS. See references/phone-editing.md.'
                          if motion_errors else 'Current delivered artifacts are unchanged; no rerender needed unless making a new edit.'
                          if current_release else detail['nextAction'],
            'note': 'Recorded machine times exclude research, writing, user waits and perceptual review. A resume may reuse these steps; these are not an end-to-end completion promise.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    parser.add_argument("--probe-runtime", action="store_true")
    parser.add_argument("--summary", action="store_true", help="Compact next-action and recorded timing summary; still read-only.")
    parser.add_argument("--output", type=Path, help="Optional diagnostic JSON outside the episode, e.g. output/maintenance/status.json")
    args = parser.parse_args()
    episode = resolve_episode_dir(None, args.date)
    if not episode.is_dir():
        raise SystemExit(f"Episode does not exist: {episode}")
    result = status(episode, include_video_inventory=not args.summary)
    if args.summary:
        result = concise_status(episode, result)
    from workflow_integrity import episode_issues
    integrity = episode_issues(episode)
    result['workflowIntegrity'] = {'status': 'failed' if integrity else 'approved', 'errors': integrity}
    if integrity:
        result['nextAction'] = 'Shared workflow differs from the approved baseline. Preserve the episode and report the affected shared files.'
    if args.probe_runtime:
        result["runtimeProbe"] = probe_runtime(json.loads((PROJECT_DIR / "runtime.paths.json").read_text(encoding="utf-8-sig")))
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        if args.output.resolve().is_relative_to(episode.resolve()):
            raise SystemExit("Diagnostic output must stay outside the episode to preserve its files.")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
