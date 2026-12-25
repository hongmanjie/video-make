from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from episode_paths import PROJECT_DIR, validate_date


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Package stable episode deliverable filenames.")
    parser.add_argument("--date", required=True)
    parser.add_argument("--prepare", action="store_true", help="Stage current text/data for final validation without claiming final QA has passed.")
    args = parser.parse_args()
    episode_date = validate_date(args.date)
    episode_dir = PROJECT_DIR / episode_date
    public_dir = episode_dir / "public"
    output_dir = episode_dir / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    packaged_names = [
        "captions.json", "cue.json", "sources.json", "final-narration.txt",
        "douyin-copy.txt", "wechat-video-copy.txt",
    ]
    package_phase = "prepared"
    if episode_date >= "2026-09-01" and not args.prepare:
        final_report = episode_dir / "qa" / "release-check-final.json"
        # The final gate validates the stable deliverables produced below, then
        # packaging is run again to embed the passed final QA reports. This
        # keeps the new final-package requirement from creating a circular
        # dependency on the first packaging pass.
        if final_report.is_file():
            final_payload = json.loads(final_report.read_text(encoding="utf-8"))
            if final_payload.get("status") != "passed":
                raise SystemExit("Final release gate has not passed; packaging is blocked")
            package_phase = "final"
            # New episodes use the same-context visual review in qa/. Keep the
            # older data/visual_draft_review.json path for archived episodes.
            visual_review = episode_dir / "qa" / "visual_review.json"
            visual_target = "qa/visual_review.json"
            if not visual_review.is_file():
                visual_review = episode_dir / "data" / "visual_draft_review.json"
                visual_target = "qa/visual_draft_review.json"
            internal_reports = (
                (final_report, "qa/release-check-final.json"),
                (visual_review, visual_target),
            )
            for source, relative in internal_reports:
                if not source.is_file():
                    raise SystemExit(f"Missing required final QA report: {source}")
                target = output_dir / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                packaged_names.append(relative)

    content_path = episode_dir / "script" / "content.py"
    namespace: dict[str, Any] = {"__file__": str(content_path)}
    exec(compile(content_path.read_text(encoding="utf-8"), str(content_path), "exec"), namespace)

    for name in ("captions.json", "cue.json", "sources.json"):
        source = public_dir / name
        if not source.is_file():
            raise SystemExit(f"Missing public deliverable: {source}")
        shutil.copy2(source, output_dir / name)

    narration = list(namespace.get("NARRATION_SENTENCES", []))
    if not narration:
        raise SystemExit("NARRATION_SENTENCES is empty")
    narration_text = "\n\n".join(str(sentence).strip() for sentence in narration) + "\n"
    (output_dir / "final-narration.txt").write_text(
        narration_text,
        encoding="utf-8",
    )

    copies = {
        "douyin-copy.txt": str(namespace.get("DOUYIN_COPY", "")).strip(),
        "wechat-video-copy.txt": str(namespace.get("WECHAT_VIDEO_COPY", "")).strip(),
    }
    if int(namespace.get("PUBLISH_TITLE_POLICY_VERSION", 0)) >= 2:
        copies["bilibili-title.txt"] = str(namespace.get("BILIBILI_TITLE", "")).strip()
        packaged_names.append("bilibili-title.txt")
    for filename, value in copies.items():
        if not value:
            raise SystemExit(f"content.py is missing copy for {filename}")
        (output_dir / filename).write_text(value + "\n", encoding="utf-8")

    from cover_layout import cover_deliverables, validate_cover_outputs
    cover_errors, _ = validate_cover_outputs(episode_dir)
    if cover_errors:
        raise SystemExit('\n'.join(cover_errors))
    packaged_names.extend(path.name for path, _ in cover_deliverables(episode_dir).values())
    package_manifest = {
        "version": 1,
        "phase": package_phase,
        "episodeDate": episode_date,
        "contentScriptSha256": sha256_file(content_path),
        "narrationSha256": sha256_text(narration_text),
        "ttsTextSha256": sha256_text("".join(str(sentence).strip() for sentence in narration)),
        "files": {name: sha256_file(output_dir / name) for name in packaged_names},
    }
    (output_dir / "package-manifest.json").write_text(
        json.dumps(package_manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        json.dumps(
            {
                "episodeDate": episode_date,
                "phase": package_phase,
                "output": str(output_dir),
                "packaged": [*packaged_names, "package-manifest.json"],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()

