"""Run the narration gate and the dbs-inspired editorial gate together."""

from __future__ import annotations

import argparse
import json

from episode_paths import PROJECT_DIR, validate_date
from narration_review import check_narration, load_content
from review_editorial_quality import (
    EDITORIAL_REVIEW_POLICY_START_DATE,
    check_editorial_quality,
    load_json,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Review final narration and structured editorial quality before TTS."
    )
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    episode_date = validate_date(args.date)
    episode_dir = PROJECT_DIR / episode_date
    content = load_content(episode_dir / "script" / "content.py")
    narration_path = episode_dir / "data" / "narration_review.json"
    review = load_json(narration_path) if narration_path.is_file() else None
    errors = check_narration(content, review)
    editorial_errors: list[str] = []
    if episode_date >= EDITORIAL_REVIEW_POLICY_START_DATE:
        editorial_path = episode_dir / "data" / "editorial_review.json"
        editorial_review = load_json(editorial_path) if editorial_path.is_file() else None
        editorial_errors = check_editorial_quality(
            content, editorial_review, episode_date=episode_date
        )
        errors.extend(f"Editorial quality: {error}" for error in editorial_errors)
    payload = {
        "date": episode_date,
        "status": "passed" if not errors else "failed",
        "errors": errors,
        "editorialQualityPolicy": (
            "required" if episode_date >= EDITORIAL_REVIEW_POLICY_START_DATE else "legacy-exempt"
        ),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(0 if not errors else 1)


if __name__ == "__main__":
    main()
