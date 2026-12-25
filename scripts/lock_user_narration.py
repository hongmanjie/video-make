from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

from episode_paths import PROJECT_DIR, resolve_episode_dir


def load_content(path: Path):
    spec = importlib.util.spec_from_file_location("lock_user_narration_content", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def canonical_lines(text: str) -> str:
    return "".join(line.strip() for line in text.splitlines() if line.strip())


def digest_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest().upper()


def digest_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Lock the current episode's complete narration without creating shared samples."
    )
    parser.add_argument("--date", required=True)
    parser.add_argument(
        "--source",
        choices=("user-provided", "user-edited", "user-approved-unchanged", "user-authorized-repair"),
        default=None,
    )
    parser.add_argument("--user-instruction", default="")
    args = parser.parse_args()
    episode_dir = resolve_episode_dir(None, args.date)
    content = load_content(episode_dir / "script" / "content.py")

    if args.source is None:
        args.source = "user-provided" if getattr(content, "NARRATION_SOURCE", "") == "user-provided" else "user-edited"
    direct = args.source == "user-provided"
    if int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5 and not args.user_instruction.strip():
        raise SystemExit("Record the actual user approval with --user-instruction.")

    ai_draft = episode_dir / str(getattr(content, "NARRATION_AI_DRAFT_FILE", "input/narration-ai-draft.txt"))
    user_final = episode_dir / str(getattr(content, "NARRATION_USER_FINAL_FILE", "input/narration-user-final.txt"))
    learning = episode_dir / "data" / "narration-edit-learning.md"
    if args.source == "user-approved-unchanged" and (not learning.exists() or not learning.read_text(encoding="utf8").strip()):
        learning.write_text("用户原样批准；无改稿差异，不新增用户改稿样本。\n", encoding="utf-8")
    required = [(user_final, "complete final narration")]
    if not direct:
        required.extend([(ai_draft, "AI complete draft"), (learning, "edit-learning summary")])
    for path, label in required:
        if not path.resolve().is_relative_to(episode_dir.resolve()):
            raise SystemExit("Narration inputs must stay in the current episode.")
        if not path.is_file() or not path.read_text(encoding="utf-8").strip():
            raise SystemExit(f"Missing {label}: {path}")

    sentences = [str(value).strip() for value in getattr(content, "NARRATION_SENTENCES", [])]
    if not sentences:
        raise SystemExit("NARRATION_SENTENCES is empty.")
    final_text = user_final.read_text(encoding="utf-8").strip()
    ai_draft_text = "" if direct else ai_draft.read_text(encoding="utf-8").strip()
    edited = canonical_lines(ai_draft_text) != canonical_lines(final_text)
    if args.source == "user-edited" and not edited:
        raise SystemExit(
            "AI draft and user final are identical. An unchanged approval may be locked, "
            "use --source user-approved-unchanged."
        )
    if args.source == "user-approved-unchanged" and edited:
        raise SystemExit(
            "The final narration differs from the AI draft; use --source user-edited."
        )
    content_text = "".join(sentences)
    if canonical_lines(final_text) != canonical_lines(content_text):
        raise SystemExit(
            "NARRATION_SENTENCES differs from input/narration-user-final.txt. "
            "Preserve the user's wording exactly; only sentence line breaks may differ."
        )
    if str(getattr(content, "NARRATION_SOURCE", "")) != args.source:
        raise SystemExit(f"content.NARRATION_SOURCE must be {args.source!r} before locking.")

    lock = {
        "version": 2,
        "status": "passed",
        "source": args.source,
        "userInstruction": args.user_instruction.strip(),
        "userFinalFile": user_final.relative_to(episode_dir).as_posix(),
        "aiDraftFile": "" if direct else ai_draft.relative_to(episode_dir).as_posix(),
        "userFinalFileSha256": digest_file(user_final),
        "aiDraftFileSha256": "" if direct else digest_file(ai_draft),
        "narrationTextSha256": digest_text(canonical_lines(content_text)),
        "sentenceCount": len(sentences),
        "lockedAt": datetime.now().astimezone().isoformat(),
        "sampleFile": "",
        "sampleSha256": "",
        "learningFile": "" if direct else learning.relative_to(episode_dir).as_posix(),
        "learningSha256": "" if direct else digest_file(learning),
    }
    lock_path = episode_dir / str(getattr(content, "NARRATION_LOCK_FILE", "data/narration_lock.json"))
    lock_path.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    derived_path = episode_dir / str(
        getattr(content, "DERIVED_LOCK_FILE", "data/derived_content_lock.json")
    )
    new_narration_hash = str(lock["narrationTextSha256"])
    needs_reset = True
    if derived_path.is_file():
        try:
            previous = json.loads(derived_path.read_text(encoding="utf-8"))
            needs_reset = (
                str(previous.get("narrationTextSha256", "")).upper() != new_narration_hash
                or previous.get("status") != "passed"
            )
        except (OSError, json.JSONDecodeError):
            needs_reset = True
    if needs_reset:
        derived_path.parent.mkdir(parents=True, exist_ok=True)
        derived_path.write_text(
            json.dumps(
                {
                    "version": 1,
                    "status": "needs_regeneration",
                    "narrationTextSha256": new_narration_hash,
                    "derivedSha256": "",
                    "note": (
                        "User final was (re-)locked. Regenerate TITLE/TITLE_LINES, "
                        "TOPIC.summary/audienceValue/eyebrow, the required publish copy and cover-data.json "
                        "from the locked final, then run derived:lock before rendering."
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    print(
        json.dumps(
            {
                "status": "passed",
                "lock": str(lock_path),
                "sample": None,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
