"""Shared rendering/QA geometry. Missing profile preserves the old portrait."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGACY = "portrait-legacy"
LANDSCAPE = "landscape-daily-v1"
PROFILES = json.loads((ROOT / "src/daily-layouts.json").read_text(encoding="utf-8"))


def profile_name(value: dict | object) -> str:
    if isinstance(value, dict):
        name = value.get("VIDEO_LAYOUT_PROFILE", value.get("layoutProfile", LEGACY))
    else:
        name = getattr(value, "VIDEO_LAYOUT_PROFILE", LEGACY)
    if not isinstance(name, str) or name not in PROFILES:
        raise ValueError(f"Unknown VIDEO_LAYOUT_PROFILE/layoutProfile: {name!r}")
    return str(name)


def geometry(name: str = LEGACY) -> dict:
    if not isinstance(name, str) or name not in PROFILES:
        raise ValueError(f"Unknown daily layout: {name!r}")
    return PROFILES[name]


def evidence_slot(evidence: dict) -> tuple[int, int]:
    layout = geometry(profile_name(evidence))
    width = layout["evidenceContentWidth"]
    if evidence.get("visualLayout") == "evidence-wide":
        if profile_name(evidence) != LANDSCAPE:
            raise ValueError("evidence-wide requires the landscape daily profile")
        width = layout["wideEvidenceContentWidth"]
    return width, layout["evidenceContentHeight"]


def phone_size(evidence: dict, size: tuple[int, int]) -> tuple[int, int]:
    if profile_name(evidence) == LEGACY:
        return 292, round(size[1] / 3)
    scale = geometry(profile_name(evidence))["phoneScale"]
    return round(size[0] * scale), round(size[1] * scale)


def _visuals_for_comparison(actual: list, expected: list) -> list:
    """Ignore only builder-derived timing absent from the source declaration."""
    result = []
    for index, item in enumerate(actual):
        if not isinstance(item, dict) or index >= len(expected) or not isinstance(expected[index], dict):
            result.append(item)
            continue
        result.append({key: value for key, value in item.items()
                       if key not in {"startMs", "endMs"} or key in expected[index]})
    return result


def _visual_window_errors(cue: dict) -> list[str]:
    visuals = cue.get("visuals")
    if not isinstance(visuals, list) or not visuals:
        return []
    finite = lambda value: isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    start, end = cue.get("startMs"), cue.get("endMs")
    if not finite(start) or not finite(end) or end <= start:
        return [f"{cue.get('id')}: visual windows need the parent's actual audio cue bounds"]
    errors, previous_end = [], None
    for index, visual in enumerate(visuals):
        a, b = (visual.get("startMs"), visual.get("endMs")) if isinstance(visual, dict) else (None, None)
        if not finite(a) or not finite(b) or not start <= a < b <= end:
            errors.append(f"{cue.get('id')}: visual {index} must have measured times within its audio cue")
            continue
        if previous_end is not None and abs(a - previous_end) > .001:
            errors.append(f"{cue.get('id')}: visual windows must be continuous without a gap or overlap")
        previous_end = b
    return errors


def validate_timeline_layout(content: dict, timeline: dict) -> list[str]:
    if not isinstance(timeline, dict):
        return ["cue.json must be a JSON object"]
    try:
        name = profile_name(content)
        actual_name = profile_name(timeline)
    except ValueError as error:
        return [str(error)]
    errors = []
    if not isinstance(timeline.get("cues", []), list):
        return ["cue.json cues must be an array"]
    if actual_name != name:
        errors.append("cue.json layoutProfile differs from content.py; rebuild the timeline")
    layout = geometry(name)
    for field in ("width", "height", "fps"):
        if timeline.get(field) != layout[field]:
            errors.append(f"cue.json {field} must be {layout[field]} for {name}")
    for cue in timeline.get("cues", []):
        if not isinstance(cue, dict):
            continue
        errors.extend(_visual_window_errors(cue))
        mode = cue.get("visualLayout", "split")
        if mode not in {"split", "evidence-wide"}:
            errors.append(f"{cue.get('id')}: unknown visualLayout {mode!r}")
        if name == LANDSCAPE and mode == "evidence-wide" and not (cue.get("evidence") or cue.get("videoMedia")):
            errors.append(f"{cue.get('id')}: evidence-wide needs a real image/video")
        ev = cue.get("evidence")
        if isinstance(ev, dict) and name == LANDSCAPE:
            if ev.get("layoutProfile") != name or ev.get("visualLayout", "split") != mode:
                errors.append(f"{cue.get('id')}: evidence QA geometry differs from its rendered cue")
    if name == LANDSCAPE and isinstance(content.get("CUE_DEFS"), list):
        from daily_presentation import normalize_cues, current_policy
        if current_policy(content) and (timeline.get("dailyPresentationPolicy") or {}).get("version") != 2:
            errors.append("New daily presentation policy is missing; rebuild the derived timeline without changing audio.")
        for expected, actual in zip(normalize_cues(content["CUE_DEFS"], content), timeline.get("cues", [])):
            if not isinstance(expected, dict) or not isinstance(actual, dict):
                continue
            expected = dict(expected)
            if isinstance(expected.get("evidence"), dict):
                expected["evidence"] = {**expected["evidence"], "layoutProfile": LANDSCAPE,
                                        "visualLayout": expected.get("visualLayout", "split")}
            fields = set(expected) | {"evidence", "videoMedia", "focusMarks", "visualLayout"}
            for field in fields - {"startMs", "endMs", "durationMs", "index"}:
                actual_value = actual.get(field)
                if field == "visualExamples" and isinstance(actual_value, list):
                    # build_timeline adds the measured anchor time to each example;
                    # the author-facing declaration in content.py stays without it.
                    actual_value = [
                        {k: v for k, v in item.items() if k != "startMs"}
                        if isinstance(item, dict) else item
                        for item in actual_value
                    ]
                if field == "visuals" and isinstance(actual_value, list) and isinstance(expected.get(field), list):
                    actual_value = _visuals_for_comparison(actual_value, expected[field])
                if actual_value != expected.get(field):
                    errors.append(f"{actual.get('id')}: cue.{field} differs from content.py; rebuild the timeline")
    if int(content.get("DAILY_MOTION_POLICY_VERSION", 0)) >= 1:
        from daily_motion import validate_motion
        errors.extend(validate_motion(timeline))
    if content.get("VISUAL_STORY_POLICY_VERSION"):
        if timeline.get("visualStoryPolicyVersion") != content["VISUAL_STORY_POLICY_VERSION"] or timeline.get("visualStoryPlanFile") != content.get("VISUAL_STORY_PLAN_FILE", "data/visual_story_plan.json"):
            errors.append("cue.json visual story policy differs from content.py; rebuild the timeline")
    return errors
