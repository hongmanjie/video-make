from __future__ import annotations

import argparse
import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from episode_paths import resolve_episode_dir
from verify_dbskill_lock import LOCK_FILE, load_lock, verify_lock


SKILLS = ("dbs-hook", "dbs-ai-check", "dbs-script-flow", "dbs-resonate")
MANIFEST_RELATIVE = Path("data/dbskill_invocations.json")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def inside_episode(episode_dir: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(episode_dir.resolve())
    except ValueError:
        return False
    return True


def relative_to_episode(episode_dir: Path, value: str) -> tuple[Path, str]:
    raw = Path(value)
    candidate = raw if raw.is_absolute() else episode_dir / raw
    candidate = candidate.resolve()
    if not inside_episode(episode_dir, candidate):
        raise SystemExit(f"Path must stay inside the episode: {value}")
    if not candidate.is_file():
        raise SystemExit(f"Invocation evidence file does not exist: {candidate}")
    return candidate, candidate.relative_to(episode_dir).as_posix()


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Record one live dbskill call and hash its input/output evidence."
    )
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    parser.add_argument("--skill", choices=SKILLS, required=True)
    parser.add_argument("--input-file", required=True)
    parser.add_argument("--report-file", required=True)
    parser.add_argument("--status", choices=("passed", "failed"), required=True)
    parser.add_argument("--notes", default="")
    parser.add_argument(
        "--confirm-live-skill",
        action="store_true",
        help="Explicitly attest that the Skill was loaded and run for this episode.",
    )
    args = parser.parse_args()
    if not args.confirm_live_skill:
        raise SystemExit("Refusing to create an invocation record without --confirm-live-skill.")

    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    lock_errors, lock_facts = verify_lock()
    if lock_errors:
        raise SystemExit("dbskill lock verification failed: " + " | ".join(lock_errors))
    lock = load_lock(LOCK_FILE)
    lock_skill = lock["skills"][args.skill]
    input_path, input_relative = relative_to_episode(episode_dir, args.input_file)
    report_path, report_relative = relative_to_episode(episode_dir, args.report_file)
    if report_path.stat().st_size == 0:
        raise SystemExit("Invocation report must not be empty.")

    manifest_path = episode_dir / MANIFEST_RELATIVE
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Invalid invocation manifest: {exc}") from exc
    else:
        manifest = {"version": 1, "episodeDate": episode_dir.name, "skills": {}, "events": []}
    if not isinstance(manifest, dict):
        raise SystemExit("Invocation manifest must be a JSON object.")
    manifest.setdefault("version", 1)
    manifest.setdefault("episodeDate", episode_dir.name)
    manifest.setdefault("skills", {})
    manifest.setdefault("events", [])
    if not isinstance(manifest["skills"], dict) or not isinstance(manifest["events"], list):
        raise SystemExit("Invocation manifest skills/events have the wrong shape.")

    invoked_at = now_iso()
    event = {
        "invocationId": str(uuid.uuid4()),
        "skill": args.skill,
        "command": args.skill,
        "executionMode": "live-skill",
        "invokedAt": invoked_at,
        "status": args.status,
        "inputFile": input_relative,
        "inputSha256": sha256(input_path),
        "reportFile": report_relative,
        "reportSha256": sha256(report_path),
        "lockRef": str(lock["ref"]).lower(),
        "skillSha256": str(lock_skill["skillSha256"]).lower(),
        "manifestSha256": str(lock_skill["manifestSha256"]).lower(),
        "recordedBy": "codex",
        "notes": args.notes.strip(),
    }
    manifest["skills"][args.skill] = event
    manifest["events"].append(event)
    manifest["events"] = manifest["events"][-32:]
    manifest["lockRef"] = str(lock["ref"]).lower()
    manifest["lockRepository"] = lock.get("repository")
    manifest["updatedAt"] = invoked_at
    manifest["status"] = (
        "passed"
        if all(
            isinstance(manifest["skills"].get(name), dict)
            and manifest["skills"][name].get("status") == "passed"
            and manifest["skills"][name].get("executionMode") == "live-skill"
            for name in SKILLS
        )
        else "needs_review"
    )
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "status": "passed",
                "manifest": str(manifest_path),
                "recorded": event,
                "manifestStatus": manifest["status"],
                "lock": lock_facts,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if args.status == "failed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
