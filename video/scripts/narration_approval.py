"""Bind the user's actual go-ahead to the exact spoken script; never auto-approve."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

POLICY_START_DATE = "2026-09-06"


def narration_digest(content: dict) -> str:
    sentences = content.get("NARRATION_SENTENCES", [])
    return hashlib.sha256(json.dumps(sentences, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def user_intro_override_valid(content: dict) -> bool:
    """A user-supplied opening overrides the default news-first style only."""
    record = content.get("USER_NARRATION_INTRO_OVERRIDE")
    sentences = content.get("NARRATION_SENTENCES", [])
    cues = content.get("CUE_DEFS", [])
    return bool(
        isinstance(record, dict)
        and record.get("source") == "user-submitted-final-script"
        and sentences and cues and isinstance(cues[0], dict)
        and record.get("introText") == sentences[0] == content.get("FIXED_INTRO")
        and cues[0].get("kind") == "fixedIntro"
        and record.get("narrationSha256") == narration_digest(content)
        and sentences[0] in str(record.get("userInstruction", ""))
        and str(record.get("reason", "")).strip()
    )


def check_narration_approval(content: dict, episode_dir: Path) -> list[str]:
    if episode_dir.name < POLICY_START_DATE:
        return []
    path = episode_dir / "data/narration_approval.json"
    try:
        record = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ["Present the self-reviewed draft to the user before TTS; narration_approval.json is missing."]
    if not isinstance(record, dict):
        return ["narration_approval.json must be an object."]
    errors = []
    if content.get("USER_NARRATION_INTRO_OVERRIDE") and not user_intro_override_valid(content):
        errors.append("User opening exception is stale or does not bind the actual submitted opening.")
    if record.get("status") != "approved" or record.get("approvedBy") != "user":
        errors.append("Narration awaits the user's edit/confirmation; do not generate formal TTS.")
    if not str(record.get("userInstruction") or "").strip():
        errors.append("Record the actual user instruction approving this script; never infer approval from silence.")
    try:
        datetime.fromisoformat(str(record.get("approvedAt", "")).replace("Z", "+00:00"))
    except ValueError:
        errors.append("Narration approval needs an actual ISO approvedAt timestamp.")
    if not content.get("NARRATION_SENTENCES") or record.get("narrationSha256") != narration_digest(content):
        errors.append("Narration approval is stale: the spoken script changed after approval.")
    return errors
