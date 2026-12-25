"""Validate the structured editorial review required before local TTS.

The dbs-* skills are judgment tools; this module is the deterministic gate that
checks the judgment was actually recorded instead of accepting a bare
``status=passed`` checkbox.
"""

from __future__ import annotations

import argparse
import json
import runpy
from pathlib import Path
from typing import Any

from episode_paths import PROJECT_DIR, validate_date
from narration_review import validate_editorial_brief
from daily_layout import profile_name, LANDSCAPE
from narration_approval import user_intro_override_valid


EDITORIAL_REVIEW_POLICY_START_DATE = "2026-08-29"
EDITORIAL_REVIEW_VERSION = 1
ALLOWED_AI_HIT_STATUSES = {"resolved", "kept-with-reason", "deleted"}
RESONANCE_DIMENSIONS = (
    "silenceRelief",
    "gratification",
    "stanceFrame",
    "propagationEntry",
    "beliefAction",
)
# 固定片头后的爆点句禁止用空壳悬念开头；只拦开头位置，句中出现不算。
# 自 2026-09-06 起“重磅”系允许（情绪必须锚定事实）；仍拦无信息的空壳词。
BOMB_BANNED_OPENERS = (
    "今天最大的新闻",
    "值得注意的是",
    "一起来看看",
    "快来看看",
    "首先来看",
    "我们来看",
    "接下来看",
)


def load_content(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ValueError(f"Missing episode content module: {path}")
    try:
        value = runpy.run_path(str(path))
    except (OSError, SyntaxError) as error:
        raise ValueError(f"Cannot load {path}: {error}") from error
    return value


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot parse {path}: {error}") from error


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _bool_fields(errors: list[str], value: Any, fields: tuple[str, ...], prefix: str) -> None:
    if not isinstance(value, dict):
        errors.append(f"{prefix} must be an object")
        return
    for field in fields:
        if value.get(field) is not True:
            errors.append(f"{prefix}.{field} must be true")


def check_editorial_quality(
    content: dict[str, Any], review: Any, *, episode_date: str | None = None
) -> list[str]:
    """Return blocking errors for the four dbs-inspired editorial reviews."""

    if episode_date and episode_date < EDITORIAL_REVIEW_POLICY_START_DATE:
        return []

    errors: list[str] = []
    narration = [str(item).strip() for item in content.get("NARRATION_SENTENCES", [])]
    if not narration:
        errors.append("Editorial review cannot run with empty NARRATION_SENTENCES")
    if not isinstance(review, dict):
        return ["Missing data/editorial_review.json"]

    expected_version = int(content.get("EDITORIAL_REVIEW_VERSION", EDITORIAL_REVIEW_VERSION))
    if review.get("version") != expected_version:
        errors.append(
            f"editorial_review.json must use version {expected_version}; found {review.get('version')!r}"
        )
    if review.get("status") != "passed":
        errors.append("editorial_review.json status is not passed")

    if int(content.get("NARRATION_REVIEW_VERSION", 1)) >= 3:
        errors.extend(
            validate_editorial_brief(
                review,
                version=int(content.get("NARRATION_REVIEW_VERSION", 1)),
            )
        )
        invocation = review.get("dbskillInvocations")
        if not isinstance(invocation, dict):
            errors.append("editorial_review.json.dbskillInvocations must be an object")
        else:
            if invocation.get("required") is not True:
                errors.append("editorial_review.json.dbskillInvocations.required must be true")
            if invocation.get("status") != "passed":
                errors.append("editorial_review.json.dbskillInvocations.status must be passed")
            if invocation.get("manifest") != "data/dbskill_invocations.json":
                errors.append("editorial_review.json.dbskillInvocations.manifest must point to data/dbskill_invocations.json")
            if set(invocation.get("skills", [])) != {
                "dbs-hook",
                "dbs-ai-check",
                "dbs-script-flow",
                "dbs-resonate",
            }:
                errors.append("editorial_review.json.dbskillInvocations.skills must list the four dbskill skills")

    front = review.get("frontFiveSecondReview")
    user_intro = profile_name(content) == LANDSCAPE and user_intro_override_valid(content)
    # Explicitly report the greeting's weaker first five seconds; do not claim
    # the opening itself is a concrete news hook to satisfy the default style.
    front_fields = (
        "independentUnderstandable", "credibility", "oralFriendly", "bombSentenceConcrete"
    ) if user_intro else (
        "independentUnderstandable", "concreteHook", "credibility",
        "promiseMatch", "oralFriendly", "bombSentenceConcrete"
    )
    _bool_fields(
        errors,
        front,
        front_fields,
        "frontFiveSecondReview",
    )
    if user_intro and (not isinstance(front, dict) or front.get("userIntroOverride") is not True or not _nonempty(front.get("userIntroTradeoff"))):
        errors.append("Record the user opening override and its actual first-five-second tradeoff")
    lead_index = 1 if user_intro or profile_name(content) != LANDSCAPE else 0
    if len(narration) > lead_index:
        if not isinstance(front, dict) or front.get("afterIntroSentence") != narration[lead_index]:
            errors.append(
                "frontFiveSecondReview.afterIntroSentence must equal the actual opening news sentence"
            )
        bomb = str(narration[lead_index])
        if len(bomb) > 60:
            errors.append(
                "The opening news sentence must stay within 60 chars; split off background"
            )
        for opener in BOMB_BANNED_OPENERS:
            if bomb.startswith(opener):
                errors.append(
                    f"The bomb opening sentence must not start with filler opener {opener!r}"
                )
                break
    front_review = review.get("frontFiveSecondReview")
    if not isinstance(front_review, dict) or not _nonempty(front_review.get("bombSelectionReason")):
        errors.append(
            "frontFiveSecondReview.bombSelectionReason must explain why this story opens the episode"
        )

    ai_check = review.get("aiCheck")
    if not isinstance(ai_check, dict):
        errors.append("aiCheck must be an object")
    else:
        if ai_check.get("framework") != "dbs-ai-check":
            errors.append("aiCheck.framework must be dbs-ai-check")
        if ai_check.get("status") != "passed":
            errors.append("aiCheck.status is not passed")
        if ai_check.get("checkedSentenceCount") != len(narration):
            errors.append("aiCheck.checkedSentenceCount must equal final narration sentence count")
        if not _nonempty(ai_check.get("rewriteSummary")):
            errors.append("aiCheck.rewriteSummary must record the diagnostic result")
        hits = ai_check.get("hits")
        if not isinstance(hits, list):
            errors.append("aiCheck.hits must be an array")
        else:
            for index, hit in enumerate(hits):
                if not isinstance(hit, dict):
                    errors.append(f"aiCheck.hits[{index}] must be an object")
                    continue
                if hit.get("status") not in ALLOWED_AI_HIT_STATUSES:
                    errors.append(
                        f"aiCheck.hits[{index}].status must be one of "
                        f"{sorted(ALLOWED_AI_HIT_STATUSES)}"
                    )
                if not _nonempty(hit.get("text")):
                    errors.append(f"aiCheck.hits[{index}] must point to exact text")
                if not _nonempty(hit.get("reason")):
                    errors.append(f"aiCheck.hits[{index}] needs an edit/keep reason")
                sentence_index = hit.get("sentenceIndex")
                if not isinstance(sentence_index, int) or isinstance(sentence_index, bool) or not (
                    0 <= sentence_index < len(narration)
                ):
                    errors.append(
                        f"aiCheck.hits[{index}].sentenceIndex must point to a final narration sentence"
                    )
                elif _nonempty(hit.get("text")) and hit.get("status") != "deleted" and hit["text"] not in narration[sentence_index]:
                    errors.append(
                        f"aiCheck.hits[{index}].text must be an exact phrase in sentenceIndex"
                    )

    flow = review.get("scriptFlow")
    if not isinstance(flow, dict):
        errors.append("scriptFlow must be an object")
    else:
        if flow.get("framework") != "dbs-script-flow":
            errors.append("scriptFlow.framework must be dbs-script-flow")
        if flow.get("status") != "passed":
            errors.append("scriptFlow.status is not passed")
        sections = flow.get("sections")
        if not isinstance(sections, list) or not sections:
            errors.append("scriptFlow.sections must contain the actual narrative sections")
        else:
            covered_indexes: list[int] = []
            for index, section in enumerate(sections):
                if not isinstance(section, dict) or not _nonempty(section.get("name")):
                    errors.append(f"scriptFlow.sections[{index}] needs a name")
                    continue
                sentence_indexes = section.get("sentenceIndexes")
                if not isinstance(sentence_indexes, list) or not sentence_indexes:
                    errors.append(f"scriptFlow.sections[{index}] needs sentenceIndexes")
                elif any(
                    isinstance(item, bool)
                    or not isinstance(item, int)
                    or item < 0
                    or item >= len(narration)
                    for item in sentence_indexes
                ):
                    errors.append(f"scriptFlow.sections[{index}] contains an invalid sentence index")
                else:
                    covered_indexes.extend(sentence_indexes)
            if len(covered_indexes) != len(set(covered_indexes)) or sorted(set(covered_indexes)) != list(range(len(narration))):
                errors.append("scriptFlow.sections must cover every final narration sentence exactly once")
        unresolved = flow.get("unresolvedJumps")
        if unresolved != []:
            errors.append("scriptFlow.unresolvedJumps must be an empty array")
        if not _nonempty(flow.get("densityDecision")):
            errors.append("scriptFlow.densityDecision must explain the final information density")

    resonance = review.get("resonance")
    if not isinstance(resonance, dict):
        errors.append("resonance must be an object")
    else:
        if resonance.get("framework") != "dbs-resonate":
            errors.append("resonance.framework must be dbs-resonate")
        if resonance.get("status") != "passed":
            errors.append("resonance.status is not passed")
        if not _nonempty(resonance.get("coreMechanism")):
            errors.append("resonance.coreMechanism must identify one core mechanism")
        if not _nonempty(resonance.get("audienceTakeaway")):
            errors.append("resonance.audienceTakeaway must state the changed judgment or action")
        dimensions = resonance.get("dimensions")
        if not isinstance(dimensions, dict):
            errors.append("resonance.dimensions must be an object")
        else:
            for dimension in RESONANCE_DIMENSIONS:
                record = dimensions.get(dimension)
                if not isinstance(record, dict):
                    errors.append(f"resonance.dimensions.{dimension} must be an object")
                    continue
                not_applicable = profile_name(content) == LANDSCAPE and record.get("status") == "not-applicable"
                if not_applicable:
                    if not _nonempty(record.get("reason")) or len(record["reason"].strip()) < 10:
                        errors.append(f"resonance.dimensions.{dimension}: explain specifically why this psychological mechanism is not applicable")
                    continue
                if record.get("status") != "passed":
                    errors.append(f"resonance.dimensions.{dimension}.status must be passed")
                if not _nonempty(record.get("evidence")):
                    errors.append(f"resonance.dimensions.{dimension}.evidence must point to the script")

    rewrite_ledger = review.get("rewriteLedger")
    if not isinstance(rewrite_ledger, list):
        errors.append("rewriteLedger must be an array")
    else:
        for index, record in enumerate(rewrite_ledger):
            if not isinstance(record, dict):
                errors.append(f"rewriteLedger[{index}] must be an object")
                continue
            for field in ("before", "after", "reason"):
                if not _nonempty(record.get(field)):
                    errors.append(f"rewriteLedger[{index}].{field} is required")
            if _nonempty(record.get("after")) and not any(
                record["after"] in sentence for sentence in narration
            ):
                errors.append(
                    f"rewriteLedger[{index}].after must point to the final narration"
                )
        if not rewrite_ledger and not _nonempty(review.get("noRewriteReason")):
            errors.append("An empty rewriteLedger requires noRewriteReason")

    decision = review.get("editorialDecision")
    if not isinstance(decision, dict):
        errors.append("editorialDecision must be an object")
    else:
        if not _nonempty(decision.get("coreTakeaway")):
            errors.append("editorialDecision.coreTakeaway is required")
        if decision.get("readyForTts") is not True:
            errors.append("editorialDecision.readyForTts must be true")

    return errors


def check_episode(episode_dir: Path) -> dict[str, Any]:
    content_path = episode_dir / "script" / "content.py"
    review_path = episode_dir / "data" / "editorial_review.json"
    if episode_dir.name < EDITORIAL_REVIEW_POLICY_START_DATE:
        return {
            "episodeDate": episode_dir.name,
            "status": "passed",
            "legacyExempt": True,
            "errors": [],
        }
    try:
        content = load_content(content_path)
        review = load_json(review_path)
    except ValueError as error:
        return {"episodeDate": episode_dir.name, "status": "failed", "errors": [str(error)]}
    errors = check_editorial_quality(content, review, episode_date=episode_dir.name)
    return {
        "episodeDate": episode_dir.name,
        "status": "failed" if errors else "passed",
        "legacyExempt": False,
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the dbs-inspired editorial quality gate.")
    parser.add_argument("--date", required=True, help="Episode date in YYYY-MM-DD format")
    args = parser.parse_args()
    result = check_episode(PROJECT_DIR / validate_date(args.date))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
