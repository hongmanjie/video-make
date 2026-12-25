from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

from episode_paths import PROJECT_DIR, validate_date


def load_content(path: Path):
    spec = importlib.util.spec_from_file_location("package_topic_content", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def require_passed_report(path: Path, label: str) -> dict:
    if not path.is_file():
        raise SystemExit(f"Missing {label}: {path}")
    report = json.loads(path.read_text(encoding="utf-8"))
    if report.get("status") != "passed" or report.get("errors"):
        raise SystemExit(f"{label} has not passed: {path}")
    return report


def write_if_changed(path, payload, scratch):
    if path.is_file() and path.read_bytes() == payload:
        return
    temporary = scratch/f'.{path.name}.packaging'
    temporary.write_bytes(payload)
    temporary.replace(path)


def publish_five(episode, content, renders, bindings):
    from voiceover_pipeline import atomic_json

    narration = [str(line).strip() for line in getattr(content, 'NARRATION_SENTENCES', [])]
    douyin = str(getattr(content, 'DOUYIN_COPY', '')).strip()
    if not narration or not all(narration) or not douyin:
        raise SystemExit('Missing locked narration or Douyin release copy.')
    output, qa = episode/'output', episode/'qa'
    for name in ('release-pre-render.json', 'visual_review.json'):
        if not (qa/name).is_file():
            raise SystemExit(f'Missing internal report: {qa/name}')
    files = [{'path': p.relative_to(episode).as_posix(), 'bytes': p.stat().st_size,
              'sha256': bindings[p.relative_to(episode).as_posix()].upper()} for p in renders]
    for filename, text in (('douyin-copy.txt', douyin), ('final-narration.txt', '\n\n'.join(narration))):
        path = output/filename
        payload = (text+'\n').encode('utf-8')
        write_if_changed(path, payload, qa)
        files.append({'path':path.relative_to(episode).as_posix(), 'bytes':len(payload),
                      'sha256':hashlib.sha256(payload).hexdigest().upper()})
    cue = json.loads((episode/'public/cue.json').read_text(encoding='utf-8-sig'))
    motions = {b['motion']['asset']: b['motion'] for b in cue.get('storyBeats', []) if b.get('motion')}
    credits = [{'asset':m['asset'], 'sourcePage':m['sourcePage'], **m['credit']} for m in motions.values()]
    manifest = qa/'package-manifest.json'
    index = {'version':2, 'episodeDate':episode.name, 'status':'passed',
             'releaseReport':'qa/release-final.json', 'bilibiliTitle':str(getattr(content,'BILIBILI_TITLE','')).strip(),
             'internalRecords':{'renderInputs':'public', 'productionData':'data', 'qualityReports':'qa'},
             'files':sorted(files, key=lambda file: file['path'])}
    if credits:
        index['editorialCredits'] = credits
    try:
        previous = json.loads(manifest.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        previous = {}
    if not isinstance(previous, dict) or {k:v for k,v in previous.items() if k != 'packagedAt'} != index:
        atomic_json(manifest, {**index, 'packagedAt':datetime.now().astimezone().isoformat()})
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    episode_date = validate_date(args.date)
    episode_dir = PROJECT_DIR / episode_date
    public = episode_dir / "public"
    output = episode_dir / "output"
    output.mkdir(parents=True, exist_ok=True)
    content = load_content(episode_dir / "script" / "content.py")
    compact = episode_date.replace("-", "")
    from cover_layout import cover_deliverables, publish_only, read_cover, validate_cover_outputs
    cover = read_cover(episode_dir)
    cover_errors, _ = validate_cover_outputs(episode_dir)
    if cover_errors:
        raise SystemExit('\n'.join(cover_errors))
    required_renders = (output / f'final-ai-topic-{compact}.mp4',
                        *(value[0] for value in cover_deliverables(episode_dir, cover).values()))
    for path in required_renders:
        if not path.is_file() or path.stat().st_size == 0:
            raise SystemExit(f"Missing final render: {path}")

    final_release_path = episode_dir / "qa" / "release-final.json"
    release = require_passed_report(final_release_path, "passed final release report")
    from release_binding import final_bindings
    import media_review
    if media_review.enabled(episode_dir, vars(content)):
        current = media_review.review_status(episode_dir, vars(content))
        if current['errors'] or current != release.get('facts', {}).get('mediaReview'):
            raise SystemExit('本期音视频审查未完成或不匹配。按 references/episode-review.md 复核并重新 -Finalize。')
    bindings = final_bindings(episode_dir)
    if release.get('facts',{}).get('artifactBindings') != bindings:
        raise SystemExit('Final QA is missing or stale for current artifacts. Run render_episode.ps1 -Date '+episode_date+' -Finalize to validate and package; do not rerender unchanged media.')
    if publish_only(cover):
        manifest_path = publish_five(episode_dir, content, required_renders, bindings)
        print(json.dumps({'episodeDate':episode_date, 'output':str(output),
                          'manifest':str(manifest_path), 'files':5}, ensure_ascii=False))
        return

    deliverables: list[Path] = list(required_renders)
    sync_receipt=Path(str(required_renders[0])+'.audio-sync.json')
    if sync_receipt.is_file(): deliverables.append(sync_receipt)
    for name in ("captions.json", "cue.json", "sources.json", "topic.json", "cover-data.json", "cover-imagegen.json"):
        source = public / name
        if not source.is_file():
            raise SystemExit(f"Missing public deliverable: {source}")
        target = output / name
        shutil.copy2(source, target)
        deliverables.append(target)

    voiceover = public / str(getattr(content, "AUDIO_FILE", "voiceover/final_voice.mp3"))
    boundaries = public / str(getattr(content, "BOUNDARY_FILE", "voiceover/final_voice-boundaries.json"))
    for source, filename in (
        (voiceover, "final-voiceover.mp3"),
        (boundaries, "final-voiceover-boundaries.json"),
    ):
        if not source.is_file() or source.stat().st_size == 0:
            raise SystemExit(f"Missing final voice deliverable: {source}")
        target = output / filename
        shutil.copy2(source, target)
        deliverables.append(target)
    # Retain the speech-only QA track and additionally deliver the exact program
    # audio used by Remotion; never rename a WAV to an MP3 extension.
    from source_inserts import PLAN, RECEIPT, PROGRAM
    if (episode_dir/PLAN).is_file():
        source = public/PROGRAM
        target = output/'final-program.wav'
        shutil.copy2(source,target)
        deliverables.append(target)

    from topic_soundtrack import enabled as soundtrack_enabled, PROGRAM as SOUNDTRACK, RECEIPT as SOUNDTRACK_RECEIPT
    if soundtrack_enabled(vars(content)):
        for source,filename in ((public/SOUNDTRACK,"final-soundtrack.wav"),(episode_dir/SOUNDTRACK_RECEIPT,"topic-soundtrack-build.json")):
            target=output/filename
            shutil.copy2(source,target)
            deliverables.append(target)

    cue_data = json.loads((public / 'cue.json').read_text(encoding='utf-8-sig'))
    motions = {beat['motion']['asset']: beat['motion'] for beat in cue_data.get('storyBeats', []) if beat.get('motion')}
    credits_path = output / 'editorial-credits.txt'
    if motions:
        lines = []
        for motion in motions.values():
            credit = motion['credit']
            lines.append(f"{credit['title']} — {credit['creator']}\n{motion['sourcePage']}\n"
                         f"{credit['license']}: {credit['licenseUrl']}\n片中作短反应插画使用；转码、裁段，可能加灰度和字效。")
        credits_path.write_text('\n\n'.join(lines) + '\n', encoding='utf-8')
        deliverables.append(credits_path)
    else:
        credits_path.unlink(missing_ok=True)

    narration = [str(value).strip() for value in getattr(content, "NARRATION_SENTENCES", [])]
    if not narration:
        raise SystemExit("NARRATION_SENTENCES is empty")
    narration_path = output / "final-narration.txt"
    narration_path.write_text("\n\n".join(narration) + "\n", encoding="utf-8")
    deliverables.append(narration_path)
    copies = {
        "douyin-copy.txt": str(getattr(content, "DOUYIN_COPY", "")).strip(),
        "wechat-video-copy.txt": str(getattr(content, "WECHAT_VIDEO_COPY", "")).strip(),
        **({"bilibili-title.txt": str(getattr(content, "BILIBILI_TITLE", "")).strip()} if int(getattr(content, "PUBLISH_TITLE_POLICY_VERSION", 0)) >= 2 else {}),
    }
    for filename, value in copies.items():
        if not value:
            raise SystemExit(f"Missing release copy: {filename}")
        target = output / filename
        target.write_text(value + "\n", encoding="utf-8")
        deliverables.append(target)
    policy_version = int(getattr(content, "EVIDENCE_POLICY_VERSION", 0))
    qa_files = (
        "topic_selection.json", "narration_review.json", "dbskill_invocations.json",
        "evidence_manifest.json",
        "audio_analysis.json", "voice_identity.json", "voice_continuity.json",
        "audio_listen_review.json",
    )
    if policy_version >= 3:
        qa_files += ("narration_lock.json", "narration-edit-learning.md")
    else:
        qa_files += ("middle_media_review.json",)
    if policy_version >= 5:
        qa_files += ("timeline_build.json",)
    if int(getattr(content, 'AUDIO_QA_POLICY_VERSION', 1)) >= 3:
        qa_files += ('audio_quality.json', 'alignment_coverage.json')
    if (episode_dir/PLAN).is_file():
        qa_files += (Path(PLAN).name, Path(RECEIPT).name)
    elif (episode_dir/'data/original_audio_regions.json').is_file():
        qa_files += ('original_audio_regions.json',)
    if getattr(content,"NARRATION_SOURCE","") == "user-provided":
        qa_files = tuple(f for f in qa_files if f not in ("dbskill_invocations.json","narration-edit-learning.md"))
    qa_package = output / "qa"
    qa_package.mkdir(parents=True, exist_ok=True)
    if motions:
        from prepare_reaction_clip import paths as motion_paths
        editorial = qa_package / 'editorial'
        editorial.mkdir(exist_ok=True)
        for relative in motions:
            _, receipt = motion_paths(episode_dir, relative)
            target = editorial / receipt.name
            shutil.copy2(receipt, target)
            deliverables.append(target)
    for name in qa_files:
        source = episode_dir / "data" / name
        if not source.is_file():
            raise SystemExit(f"Missing QA data: {source}")
        target = qa_package / name
        shutil.copy2(source, target)
        deliverables.append(target)
    dbskill_reports = episode_dir / "data" / "dbskill"
    if dbskill_reports.is_dir():
        for source in sorted(path for path in dbskill_reports.rglob("*") if path.is_file()):
            target = qa_package / "dbskill" / source.relative_to(dbskill_reports)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            deliverables.append(target)

    for name in ("release-pre-render.json", "release-final.json", "visual_review.json"):
        source = episode_dir / "qa" / name
        if not source.is_file():
            raise SystemExit(f"Missing final QA report: {source}")
        target = qa_package / name
        shutil.copy2(source, target)
        deliverables.append(target)

    unique_deliverables = sorted(set(deliverables), key=lambda value: value.as_posix().lower())
    manifest = {
        "version": 1,
        "episodeDate": episode_date,
        "status": "passed",
        "packagedAt": datetime.now().astimezone().isoformat(),
        "releaseReport": "qa/release-final.json",
        "files": [
            {
                "path": path.relative_to(output).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
            for path in unique_deliverables
        ],
    }
    manifest_path = output / "package-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "episodeDate": episode_date,
                "output": str(output),
                "manifest": str(manifest_path),
                "files": len(unique_deliverables),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
