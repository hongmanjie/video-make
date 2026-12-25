from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from episode_paths import PROJECT_DIR


LOCK_FILE = PROJECT_DIR / "references" / "dbskill-lock.json"
EXPECTED_SKILLS = ("dbs-hook", "dbs-ai-check", "dbs-script-flow", "dbs-resonate")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def codex_skills_root() -> Path:
    configured_home = os.environ.get("CODEX_HOME", "").strip()
    if configured_home:
        return Path(configured_home).expanduser() / "skills"
    return Path.home() / ".codex" / "skills"


def _inside(root: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def load_lock(lock_path: Path = LOCK_FILE) -> dict[str, Any]:
    return json.loads(lock_path.read_text(encoding="utf-8"))


def verify_lock(
    lock_path: Path = LOCK_FILE,
    skills_root: Path | None = None,
) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    facts: dict[str, Any] = {
        "lockFile": str(lock_path),
        "skillsRoot": str(skills_root or codex_skills_root()),
        "skills": {},
    }
    if not lock_path.is_file():
        return [f"Missing dbskill lock file: {lock_path}"], facts
    try:
        lock = load_lock(lock_path)
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Invalid dbskill lock file: {exc}"], facts

    if lock.get("repository") != "https://github.com/dontbesilent2025/dbskill":
        errors.append("dbskill lock repository is not the approved GitHub repository.")
    ref = str(lock.get("ref", "")).strip().lower()
    if lock.get("refType") != "commit" or not COMMIT_RE.fullmatch(ref):
        errors.append("dbskill lock ref must be a full 40-character commit SHA.")
    locked_skills = lock.get("skills")
    if not isinstance(locked_skills, dict):
        return errors + ["dbskill lock skills must be an object."], facts

    root = (skills_root or codex_skills_root()).resolve()
    for skill_name in EXPECTED_SKILLS:
        item = locked_skills.get(skill_name)
        skill_facts: dict[str, Any] = {"status": "failed"}
        facts["skills"][skill_name] = skill_facts
        if not isinstance(item, dict):
            errors.append(f"dbskill lock has no entry for {skill_name}.")
            continue
        skill_error_start = len(errors)
        relative_path = str(item.get("path", "")).strip()
        expected_skill = (root / skill_name).resolve()
        skill_facts["path"] = str(expected_skill)
        skill_facts["lockedPath"] = relative_path
        if relative_path != f"skills/{skill_name}":
            errors.append(f"dbskill lock path for {skill_name} is not skills/{skill_name}.")
        if not _inside(root, expected_skill) or expected_skill.name != skill_name:
            errors.append(f"Unsafe dbskill path for {skill_name}: {expected_skill}")
        if not expected_skill.is_dir():
            errors.append(f"Installed dbskill skill is missing: {expected_skill}")
            continue
        skill_file = str(item.get("skillFile", "SKILL.md")).strip()
        manifest_file = str(item.get("manifestFile", "agents/openai.yaml")).strip()
        expected_skill_file = expected_skill / skill_file
        expected_manifest_file = expected_skill / manifest_file
        if not expected_skill_file.is_file():
            errors.append(f"Missing {skill_name} skill file: {expected_skill_file}")
            continue
        if not expected_manifest_file.is_file():
            errors.append(f"Missing {skill_name} manifest: {expected_manifest_file}")
            continue
        actual_skill_hash = sha256(expected_skill_file)
        actual_manifest_hash = sha256(expected_manifest_file)
        skill_facts.update(
            {
                "skillSha256": actual_skill_hash,
                "manifestSha256": actual_manifest_hash,
                "expectedSkillSha256": str(item.get("skillSha256", "")).lower(),
                "expectedManifestSha256": str(item.get("manifestSha256", "")).lower(),
            }
        )
        if actual_skill_hash != str(item.get("skillSha256", "")).strip().lower():
            errors.append(f"{skill_name} SKILL.md hash does not match dbskill-lock.json.")
        if actual_manifest_hash != str(item.get("manifestSha256", "")).strip().lower():
            errors.append(f"{skill_name} agents/openai.yaml hash does not match dbskill-lock.json.")
        skill_facts["status"] = "passed" if len(errors) == skill_error_start else "failed"

    facts["ref"] = ref
    facts["repository"] = lock.get("repository")
    facts["status"] = "failed" if errors else "passed"
    return errors, facts


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify installed dbskill files against the project lock.")
    parser.add_argument("--skills-root", help="Override the Codex skills directory for testing.")
    args = parser.parse_args()
    root = Path(args.skills_root).expanduser() if args.skills_root else None
    errors, facts = verify_lock(skills_root=root)
    report = {"status": "failed" if errors else "passed", "errors": errors, "facts": facts}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
