from __future__ import annotations

import argparse
import hashlib
import json
import re
import runpy
from collections import Counter
from pathlib import Path
from typing import Any

from episode_paths import PROJECT_DIR, validate_date
from verify_dbskill_lock import EXPECTED_SKILLS, LOCK_FILE, load_lock, sha256, verify_lock


MECHANICAL_TERMS = (
    "值得注意的是",
    "可以确认的是",
    "官方页面显示",
    "进一步布局",
    "释放信号",
    "释放出一个信号",
    "另一项变化",
    "最后来看",
    "开发工具这边",
    "在开放权重模型这条路上安静了一阵",
    "重新拥抱开源派",
)
MECHANICAL_OPENERS = (
    "另一项",
    "另外",
    "与此同时",
    "接下来",
    "最后来看",
    "再来看",
    "目前来看",
)
SOURCE_RESIDUE_TERMS = (
    "ModelScope",
    "Hugging Face",
    "把它标成",
    "把他标成",
    "页面把它标成",
    "页面列出",
    "官方模型卡给了一张",
    "官方表格显示",
    "按官方对比表",
    "表里同时列出",
    "表里还有",
    "它能证明的是",
    "这个数字来自",
    "ModelScope页面",
    "Hugging Face页面",
    "模型页直接",
    "页面上已经",
    "给了直接入口",
    "要说边界",
    "分水岭在这儿",
)
GENERIC_SOURCE_CAVEAT_PATTERNS = (
    re.compile(r"这(?:条消息)?(?:只是|仅是|是|属于)(?:传闻|爆料)[，,；;。 ]*(?:所以(?:说)?[，, ]*)?(?:不能说(?:成)?|不能当作|不代表|不等于).{0,30}(?:谷歌|Google|官方|厂商|公司).{0,8}(?:确认|官宣|发布)", re.I),
    re.compile(r"这是(?:用户|网友|社区)(?:自己)?的?说法[，,；;。 ]*(?:但)?官方(?:还|尚)?(?:没有|未)确认"),
    re.compile(r"(?:这|该)(?:一)?说法[，,；;。 ]*(?:但)?官方(?:还|尚)?(?:没有|未)确认"),
)
# A result should not be followed by a boilerplate lesson about what the
# result does not prove. Keep concrete boundaries (amount, date, scope,
# eligibility, responsibility, or a named unconfirmed claim) in the copy;
# reject only the generic benchmark/attribution disclaimers users repeatedly
# flagged as meaningless.
GENERIC_FACT_CAVEAT_PATTERNS = (
    re.compile(
        r"这(?:只|仅)是一项(?:性能)?(?:基准|测试|榜单|测评|数据|成绩)"
        r"[，,；; ]*(?:不能|不代表|不等于|无法)(?:直接)?(?:说成|说明|证明)?"
        r".{0,24}(?:所有|全面|整体|各项|任何).{0,16}(?:任务|能力|表现|领先|更强)"
    ),
    re.compile(
        r"(?:这是|属于|来自)?第三方(?:的)?(?:信息|说法|数据|测试|实测|测评|榜单)?"
        r"[，,；; ]*(?:不能|不代表|不等于|无法).{0,24}(?:官方|厂商|公司)"
    ),
)
REPETITIVE_SCAFFOLD_LIMITS = {
    "所以": 1,
    "这不是": 1,
    "不只是": 1,
    "简单来说": 1,
}
BANNED_BRAND_ALIASES = ("千问", "千 问")
STYLE_MODELS = {
    "mechanism-explainer",
    "open-weight-deployment",
    "price-permission",
    "workflow-change",
    "incident-boundary",
}
STORY_TYPES = {
    "model-release",
    "model-open-weight",
    "price-change",
    "workflow-change",
    "incident",
    "person-statement",
    "other",
}
MODEL_RELEASE_STORY_TYPES = {"model-release", "model-open-weight"}
PERFORMANCE_FOCUS_MODES = {"comparison", "fallback"}
SOURCE_SUPPORT_TYPES = {"direct", "derived", "editorial"}
INFORMATION_GAIN_TYPES = {
    "new-action",
    "scale-or-status",
    "cause-or-mechanism",
    "direct-impact",
    "necessary-boundary",
    "needed-context",
}
ALLOWED_SENTENCE_PURPOSES = {
    "hook",
    "what-changed",
    "comparison",
    "impact",
    "boundary",
    "needed-context",
    "price",
    "availability",
}
ALLOWED_COMPARISON_BASES = {
    "same-evidence",
    "frontier-strength",
    "market-relevance",
    "current-popularity",
    "price-peer",
    "previous-generation",
}
ALLOWED_COMPARATOR_ROLES = {
    "frontier-leading",
    "frontier-popular",
    "market-benchmark",
    "price-peer",
    "previous-generation",
    "same-family-peer",
}
HEADLINE_COMPARATOR_ROLES = {
    "frontier-leading",
    "frontier-popular",
    "market-benchmark",
}
# Python's Unicode ``\b`` does not split between Latin ``B`` and a following
# Chinese character, so text such as ``27.78B的模型`` used to evade the gate.
# Treat only another ASCII identifier character as a continuation of the unit.
PRECISE_SPEC_PATTERN = re.compile(r"\d+\.\d+\s*(?:GB|TB|B)(?![A-Za-z0-9_])", re.IGNORECASE)
DECIMAL_PARAMETER_PATTERN = re.compile(r"\d+\.\d+\s*B(?![A-Za-z0-9_])", re.IGNORECASE)
CLAUSE_SPLIT_PATTERN = re.compile(r"[，。；：！？!?]+")
NARRATIVE_MODES = {
    "result-first",
    "action-first",
    "quote-first",
    "conflict-first",
    "number-first",
    "boundary-first",
    "context-first",
}


def guardrail_self_check() -> list[str]:
    """Fail closed if a critical anti-robotic or comparator rule regresses."""

    errors: list[str] = []
    if not any(pattern.search("这是传闻，所以说不能说谷歌确认了新版模型。") for pattern in GENERIC_SOURCE_CAVEAT_PATTERNS):
        errors.append("Rumor copy must reject editorial boilerplate about how not to phrase the story")
    residue_probe = "ModelScope把它标成27.78B的Apache2.0模型"
    if not any(term in residue_probe for term in SOURCE_RESIDUE_TERMS):
        errors.append("Source-residue guard no longer rejects the ModelScope verification probe")
    if not DECIMAL_PARAMETER_PATTERN.search(residue_probe):
        errors.append("Decimal-parameter guard no longer matches a B unit followed by Chinese text")
    if not any(
        pattern.search("这是用户自己的说法，官方没有确认。")
        for pattern in GENERIC_SOURCE_CAVEAT_PATTERNS
    ):
        errors.append("Generic source-caveat guard no longer detects the rejected boilerplate")
    if not any(
        pattern.search("这只是一项基准，不能直接说成所有任务都领先。")
        for pattern in GENERIC_FACT_CAVEAT_PATTERNS
    ):
        errors.append("Generic benchmark-caveat guard no longer detects the rejected boilerplate")
    if not any(
        pattern.search("这是第三方信息，不能代表官方也是这样说的。")
        for pattern in GENERIC_FACT_CAVEAT_PATTERNS
    ):
        errors.append("Generic attribution-caveat guard no longer detects the rejected boilerplate")
    if not any(alias in "千问3.8 Flash" for alias in BANNED_BRAND_ALIASES):
        errors.append("Chinese Qwen brand alias guard no longer rejects the project-prohibited form")
    if {"previous-generation", "same-family-peer"}.intersection(HEADLINE_COMPARATOR_ROLES):
        errors.append("Previous-generation or same-family models became valid headline comparators")
    if not {"frontier-leading", "frontier-popular", "market-benchmark"}.issubset(
        HEADLINE_COMPARATOR_ROLES
    ):
        errors.append("Headline comparator roles no longer require a current frontier/market model")
    if not MODEL_RELEASE_STORY_TYPES.issubset(STORY_TYPES):
        errors.append("Model-release story types are no longer covered by narration review")
    if not SOURCE_SUPPORT_TYPES.issubset({"direct", "derived", "editorial"}):
        errors.append("Sentence source-support types are incomplete")
    return errors


def load_content(path: Path) -> dict[str, Any]:
    return runpy.run_path(str(path))


def story_indices(content: dict[str, Any]) -> list[tuple[int, str]]:
    result: list[tuple[int, str]] = []
    seen: set[str] = set()
    narration = list(content.get("NARRATION_SENTENCES", []))
    for index, raw in enumerate(content.get("CUE_DEFS", [])):
        if not isinstance(raw, dict):
            continue
        kind = str(raw.get("kind", ""))
        visual_type = str(raw.get("visualType", ""))
        chapter = str(raw.get("chapter", ""))
        if not chapter or chapter in seen or index >= len(narration):
            continue
        if kind == "fixedIntro" or visual_type == "intro" or kind.lower().startswith("outro"):
            continue
        seen.add(chapter)
        result.append((index, chapter))
    return result


def story_sentence_indices(content: dict[str, Any]) -> dict[str, list[int]]:
    narration = list(content.get("NARRATION_SENTENCES", []))
    result: dict[str, list[int]] = {}
    for index, raw in enumerate(content.get("CUE_DEFS", [])):
        if index >= len(narration) or not isinstance(raw, dict):
            continue
        kind = str(raw.get("kind", "")).lower()
        visual_type = str(raw.get("visualType", "")).lower()
        chapter = str(raw.get("chapter", ""))
        if not chapter or kind == "fixedintro" or visual_type == "intro" or kind.startswith("outro"):
            continue
        result.setdefault(chapter, []).append(index)
    return result


def repeated_clauses(narration: list[str]) -> list[str]:
    clauses = []
    for sentence in narration:
        for raw in CLAUSE_SPLIT_PATTERN.split(sentence):
            clause = re.sub(r"\s+", "", raw).strip("“”\"'《》【】（）()")
            if len(clause) >= 8:
                clauses.append(clause)
    return [clause for clause, count in Counter(clauses).items() if count > 1]


def review_hook_options(chapter: str, hooks: Any, *, version: int) -> list[str]:
    errors: list[str] = []
    if not isinstance(hooks, list) or len(hooks) < 2:
        return [f"Chapter {chapter} needs at least two hookOptions"]
    if version < 2:
        if len({str(hook).strip() for hook in hooks}) < 2:
            errors.append(f"Chapter {chapter} hookOptions must be meaningfully different")
        return errors
    if not all(isinstance(hook, dict) for hook in hooks):
        return [f"Chapter {chapter} version-2 hookOptions must contain text/focus objects"]
    texts = [str(hook.get("text", "")).strip() for hook in hooks]
    focuses = [str(hook.get("focus", "")).strip() for hook in hooks]
    if any(not text or not focus for text, focus in zip(texts, focuses)):
        errors.append(f"Chapter {chapter} hookOptions need non-empty text and focus")
    if len(set(texts)) < 2 or len(set(focuses)) < 2:
        errors.append(
            f"Chapter {chapter} hookOptions must use at least two genuinely different editorial focuses"
        )
    return errors


def _episode_dir_from_content(content: dict[str, Any]) -> Path | None:
    raw_file = content.get("__file__")
    if not raw_file:
        return None
    content_path = Path(str(raw_file)).resolve()
    if content_path.name != "content.py" or content_path.parent.name != "script":
        return None
    return content_path.parent.parent


def _inside_episode(episode_dir: Path, path: Path) -> bool:
    try:
        path.resolve().relative_to(episode_dir.resolve())
    except ValueError:
        return False
    return True


def load_editorial_examples() -> tuple[dict[str, dict[str, Any]], list[str]]:
    examples_path = PROJECT_DIR / "references" / "editorial-examples.jsonl"
    errors: list[str] = []
    examples: dict[str, dict[str, Any]] = {}
    if not examples_path.is_file():
        return {}, ["references/editorial-examples.jsonl is missing"]
    for line_number, raw_line in enumerate(
        examples_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not raw_line.strip():
            continue
        try:
            item = json.loads(raw_line)
        except json.JSONDecodeError as error:
            errors.append(f"editorial-examples.jsonl line {line_number} is invalid JSON: {error}")
            continue
        if not isinstance(item, dict) or not str(item.get("id", "")).strip():
            errors.append(f"editorial-examples.jsonl line {line_number} needs a non-empty id")
            continue
        example_id = str(item["id"]).strip()
        if example_id in examples:
            errors.append(f"editorial-examples.jsonl contains duplicate id {example_id!r}")
            continue
        examples[example_id] = item
    return examples, errors


def validate_editorial_brief(review: dict[str, Any], *, version: int = 3) -> list[str]:
    brief = review.get("editorialBrief")
    if not isinstance(brief, dict):
        return ["narration_review.json.editorialBrief is required for the reference-model workflow"]
    errors: list[str] = []
    style_model = str(brief.get("styleModel", "")).strip()
    if style_model not in STYLE_MODELS:
        errors.append(f"editorialBrief.styleModel is invalid: {style_model!r}")
    voice_guide = str(brief.get("voiceGuide", "")).strip()
    if not voice_guide:
        errors.append("editorialBrief.voiceGuide is required")
    else:
        guide_path = PROJECT_DIR / voice_guide
        if not guide_path.is_file():
            errors.append(f"editorialBrief.voiceGuide does not exist: {voice_guide}")
    samples = brief.get("referenceSamples")
    if not isinstance(samples, list) or not 1 <= len(samples) <= 3:
        errors.append("editorialBrief.referenceSamples must contain 1 to 3 samples")
    else:
        for sample in samples:
            sample_value = str(sample).strip()
            sample_path = PROJECT_DIR / sample_value
            if not sample_value.startswith("references/editorial-samples/") or not sample_path.is_file():
                errors.append(f"editorialBrief.referenceSamples has invalid path: {sample_value!r}")
    if not str(brief.get("selectionReason", "")).strip():
        errors.append("editorialBrief.selectionReason is required")
    if version >= 4:
        examples, example_errors = load_editorial_examples()
        errors.extend(example_errors)
        preference_ids = brief.get("preferenceExampleIds")
        if not isinstance(preference_ids, list) or not 2 <= len(preference_ids) <= 6:
            errors.append("editorialBrief.preferenceExampleIds must contain 2 to 6 example ids")
        else:
            normalized_ids = [str(value).strip() for value in preference_ids]
            if any(not value for value in normalized_ids):
                errors.append("editorialBrief.preferenceExampleIds cannot contain empty ids")
            if len(set(normalized_ids)) != len(normalized_ids):
                errors.append("editorialBrief.preferenceExampleIds must be unique")
            selected = [examples[value] for value in normalized_ids if value in examples]
            unknown = [value for value in normalized_ids if value not in examples]
            if unknown:
                errors.append(
                    "editorialBrief.preferenceExampleIds references unknown ids: "
                    + ", ".join(repr(value) for value in unknown)
                )
            statuses = {str(item.get("status", "")).strip() for item in selected}
            if "user-approved" not in statuses or "user-rejected" not in statuses:
                errors.append(
                    "editorialBrief.preferenceExampleIds must include at least one user-approved "
                    "and one user-rejected example"
                )
    return errors


def validate_editorial_selection(chapter: str, selection: Any) -> list[str]:
    if not isinstance(selection, dict):
        return [f"Chapter {chapter} needs editorialSelection for the V4 fact-selection gate"]
    errors: list[str] = []
    for field in ("coreAction", "salienceReason", "materialBoundary"):
        if not str(selection.get(field, "")).strip():
            errors.append(f"Chapter {chapter} editorialSelection.{field} is required")
    spoken_facts = selection.get("spokenFacts")
    if (
        not isinstance(spoken_facts, list)
        or not 1 <= len(spoken_facts) <= 4
        or any(not str(value).strip() for value in spoken_facts)
    ):
        errors.append(f"Chapter {chapter} editorialSelection.spokenFacts must contain 1 to 4 facts")
    audience_assumptions = selection.get("audienceAssumptions")
    if not isinstance(audience_assumptions, list) or any(
        not str(value).strip() for value in audience_assumptions
    ):
        errors.append(
            f"Chapter {chapter} editorialSelection.audienceAssumptions must be a string list"
        )
    omitted_facts = selection.get("omittedFacts")
    if not isinstance(omitted_facts, list):
        errors.append(f"Chapter {chapter} editorialSelection.omittedFacts must be a list")
    else:
        for omitted in omitted_facts:
            if (
                not isinstance(omitted, dict)
                or not str(omitted.get("fact", "")).strip()
                or not str(omitted.get("reason", "")).strip()
            ):
                errors.append(f"Chapter {chapter} omittedFacts entries need fact and reason")
    return errors


def narration_input_scope(content: dict[str, Any]) -> str:
    """Bind text review to the words and editorial structure it actually reviews."""
    fields = ("NARRATION_SENTENCES", "CAPTION_PARTS", "FIXED_INTRO", "FIXED_OUTRO",
              "TITLE", "BILIBILI_TITLE", "STORIES", "TOPICS")
    return hashlib.sha256(json.dumps({k: content.get(k) for k in fields},
        ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def visual_only_review_reuse(episode_dir: Path, manifest: dict[str, Any],
                           event: dict[str, Any], content: dict[str, Any]) -> bool:
    """Reuse the original invocation, never manufacture a new live-skill event."""
    reuse = manifest.get("visualOnlyReuse") or {}
    raw = str(reuse.get("reviewedInputFile", ""))
    snapshot = (episode_dir / raw).resolve()
    if not raw or Path(raw).is_absolute() or not _inside_episode(episode_dir, snapshot) or not snapshot.is_file():
        return False
    digest = sha256(snapshot)
    if digest != event.get("inputSha256") or digest != reuse.get("reviewedInputSha256"):
        return False
    try:
        original = runpy.run_path(str(snapshot))
        scoped = narration_input_scope(content)
        return scoped == narration_input_scope(original) == reuse.get("narrationScopeSha256")
    except (OSError, ValueError, TypeError, SyntaxError):
        return False


def validate_dbskill_invocations(
    content: dict[str, Any], review: dict[str, Any], *, episode_dir: Path | None
) -> list[str]:
    invocation_review = review.get("dbskillInvocations")
    if not isinstance(invocation_review, dict) or invocation_review.get("required") is not True:
        return ["narration_review.json.dbskillInvocations.required must be true"]
    errors: list[str] = []
    if episode_dir is None:
        return ["Cannot locate episode directory for dbskill invocation verification"]
    manifest_value = str(invocation_review.get("manifest", "")).strip()
    manifest_path = Path(manifest_value)
    if not manifest_path.is_absolute():
        manifest_path = episode_dir / manifest_path
    manifest_path = manifest_path.resolve()
    if not _inside_episode(episode_dir, manifest_path) or not manifest_path.is_file():
        return [f"dbskill invocation manifest is missing or outside the episode: {manifest_value!r}"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"Cannot parse dbskill invocation manifest: {error}"]
    if not isinstance(manifest, dict):
        return ["dbskill invocation manifest must be an object"]
    if manifest.get("status") != "passed" or invocation_review.get("status") != "passed":
        errors.append("dbskill invocation manifest and narration review must both be passed")
    lock_errors, lock_facts = verify_lock()
    if lock_errors:
        errors.extend(f"dbskill lock: {error}" for error in lock_errors)
    try:
        lock = load_lock(LOCK_FILE)
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"Cannot load dbskill lock: {error}")
        lock = {}
    if manifest.get("lockRef") != str(lock.get("ref", "")).lower():
        errors.append("dbskill invocation manifest lockRef does not match dbskill-lock.json")
    skills = manifest.get("skills")
    if not isinstance(skills, dict):
        return errors + ["dbskill invocation manifest skills must be an object"]
    declared_skills = invocation_review.get("skills")
    if not isinstance(declared_skills, list) or set(declared_skills) != set(EXPECTED_SKILLS):
        errors.append("narration_review.json dbskillInvocations.skills must list exactly the four dbskill skills")
    for skill_name in EXPECTED_SKILLS:
        event = skills.get(skill_name)
        if not isinstance(event, dict):
            errors.append(f"Missing live dbskill invocation for {skill_name}")
            continue
        if event.get("executionMode") != "live-skill" or event.get("status") != "passed":
            errors.append(f"dbskill invocation {skill_name} is not a passed live-skill event")
        if event.get("lockRef") != manifest.get("lockRef"):
            errors.append(f"dbskill invocation {skill_name} has a stale lockRef")
        for field, expected_relative in (("inputFile", "script/content.py"), ("reportFile", f"data/dbskill/{skill_name}.md")):
            raw = str(event.get(field, "")).strip()
            target = (episode_dir / raw).resolve()
            if raw != expected_relative:
                errors.append(f"dbskill invocation {skill_name}.{field} must be {expected_relative}")
            if not _inside_episode(episode_dir, target) or not target.is_file():
                errors.append(f"dbskill invocation {skill_name}.{field} is missing or outside the episode")
                continue
            hash_field = "inputSha256" if field == "inputFile" else "reportSha256"
            if str(event.get(hash_field, "")).lower() != sha256(target) and not (
                field == "inputFile" and visual_only_review_reuse(episode_dir, manifest, event, content)
            ):
                errors.append(f"dbskill invocation {skill_name}.{hash_field} does not match the file")
        report_target = (episode_dir / str(event.get("reportFile", ""))).resolve()
        if report_target.is_file():
            report_text = report_target.read_text(encoding="utf-8", errors="replace").lower()
            if skill_name not in report_text:
                errors.append(f"dbskill report for {skill_name} does not identify the live skill")
    return errors


def check_narration(
    content: dict[str, Any], review: Any | None, *, episode_dir: Path | None = None
) -> list[str]:
    errors: list[str] = guardrail_self_check()
    narration = [str(item).strip() for item in content.get("NARRATION_SENTENCES", [])]
    cue_defs = list(content.get("CUE_DEFS", []))
    if not narration:
        return ["NARRATION_SENTENCES is empty"]
    if len(narration) != len(cue_defs):
        errors.append("NARRATION_SENTENCES and CUE_DEFS counts differ")

    for index, sentence in enumerate(narration):
        for term in MECHANICAL_TERMS:
            if term in sentence:
                errors.append(f"Narration sentence {index + 1} contains mechanical wording {term!r}")
        for term in SOURCE_RESIDUE_TERMS:
            if term in sentence:
                errors.append(
                    f"Narration sentence {index + 1} speaks source-verification residue {term!r}; "
                    "state the news result or audience impact directly"
                )
        if any(pattern.search(sentence) for pattern in GENERIC_SOURCE_CAVEAT_PATTERNS):
            errors.append(
                f"Narration sentence {index + 1} uses a generic source disclaimer; "
                "the attribution is already spoken. Omit it, or name the exact unconfirmed "
                "amount/date/scope/eligibility/responsibility that materially changes the story"
            )
        if any(pattern.search(sentence) for pattern in GENERIC_FACT_CAVEAT_PATTERNS):
            errors.append(
                f"Narration sentence {index + 1} uses a generic result disclaimer; "
                "finish the fact instead of restating what a benchmark or third-party source "
                "does not prove; keep only a concrete boundary that changes the audience's judgment"
            )
        for alias in BANNED_BRAND_ALIASES:
            if alias in sentence:
                errors.append(
                    f"Narration sentence {index + 1} uses the prohibited Chinese Qwen brand alias {alias!r}; "
                    "use the official community name Qwen"
                )
        if DECIMAL_PARAMETER_PATTERN.search(sentence):
            errors.append(
                f"Narration sentence {index + 1} reads a decimal parameter count; "
                "use the public rounded model name and keep exact parameters in sources/QA"
            )

    for term, limit in REPETITIVE_SCAFFOLD_LIMITS.items():
        count = sum(sentence.count(term) for sentence in narration)
        if count > limit:
            errors.append(
                f"Narration repeats scaffold {term!r} {count} times; maximum is {limit}"
            )
    for clause in repeated_clauses(narration):
        errors.append(f"Narration repeats the same explanatory clause: {clause!r}")

    story_items = story_indices(content)
    first_story_index = {chapter: index for index, chapter in story_items}
    for index, chapter in story_items:
        sentence = narration[index].lstrip('"“”\'「」『』')
        for prefix in MECHANICAL_OPENERS:
            if sentence.startswith(prefix):
                errors.append(f"Chapter {chapter} opens with mechanical transition {prefix!r}")
        if len(sentence) < 8:
            errors.append(f"Chapter {chapter} hook is too short to establish a concrete event")

    full_text = "\n".join(narration)
    if "你最想继续追哪一条" in full_text or "你最想关注哪一条" in full_text:
        errors.append("Narration uses a generic interaction ending; close on a story-specific boundary or omit the CTA")

    if not isinstance(review, dict):
        errors.append("Missing data/narration_review.json")
        return errors
    expected_version = int(content.get("NARRATION_REVIEW_VERSION", 1))
    review_version = int(review.get("version", 0)) if str(review.get("version", "")).isdigit() else 0
    if review_version != expected_version:
        errors.append(
            f"narration_review.json must use version {expected_version}; found {review.get('version')!r}"
        )
    if expected_version >= 3:
        errors.extend(validate_editorial_brief(review, version=expected_version))
        errors.extend(
            validate_dbskill_invocations(
                content,
                review,
                episode_dir=episode_dir or _episode_dir_from_content(content),
            )
        )
    if review.get("status") != "passed":
        errors.append("narration_review.json status is not passed")
    global_checks = review.get("globalChecks")
    if not isinstance(global_checks, dict):
        errors.append("narration_review.json is missing globalChecks")
    else:
        for key in ("factsPreserved", "mechanicalPatternsCleared", "followUpChecked"):
            if global_checks.get(key) is not True:
                errors.append(f"narration_review.json globalChecks.{key} must be true")
        if not str(global_checks.get("followUpCheckedAt", "")).strip():
            errors.append("narration_review.json globalChecks.followUpCheckedAt is required")
        if expected_version >= 2:
            for key in ("audienceValueChecked", "sourceResidueCleared", "fullColdReadCompleted"):
                if global_checks.get(key) is not True:
                    errors.append(f"narration_review.json globalChecks.{key} must be true")
        if expected_version >= 4:
            for key in (
                "factValueChecked",
                "boundaryNecessityChecked",
                "audienceAssumptionsChecked",
                "connectorLogicChecked",
            ):
                if global_checks.get(key) is not True:
                    errors.append(f"narration_review.json globalChecks.{key} must be true")

        conditional_checks = {
            # “Token” is a normal architecture term; it is not by itself an
            # API-price claim. Only explicit pricing/charging language should
            # activate the price gate.
            "priceAndApiCheck": ("API", "价格", "收费", "计费", "每百万"),
            "performanceCheck": ("跑分", "榜单", "基准", "benchmark", "Benchmark", "性能"),
        }
        for key, indicators in conditional_checks.items():
            value = global_checks.get(key)
            if value not in ("passed", "not-applicable"):
                errors.append(
                    f"narration_review.json globalChecks.{key} must be 'passed' or 'not-applicable'"
                )
                continue
            if value == "not-applicable" and any(term in full_text for term in indicators):
                errors.append(
                    f"narration_review.json globalChecks.{key} cannot be 'not-applicable' "
                    "because the final narration contains a related claim"
                )

    by_chapter = {
        str(item.get("chapter")): item
        for item in review.get("stories", [])
        if isinstance(item, dict) and item.get("chapter")
    }
    source_ids = {
        str(item.get("source_id") or item.get("sourceId"))
        for item in content.get("SOURCES", [])
        if isinstance(item, dict) and (item.get("source_id") or item.get("sourceId"))
    }
    chapter_sentence_indices = story_sentence_indices(content)
    performance_chapters = {
        str(item.get("chapter", ""))
        for item in cue_defs
        if isinstance(item, dict) and str(item.get("visualType", "")) == "comparison"
    }
    cue_by_id = {
        str(item.get("id", "")): item
        for item in cue_defs
        if isinstance(item, dict) and str(item.get("id", "")).strip()
    }
    for chapter, index in first_story_index.items():
        item = by_chapter.get(chapter)
        if not item:
            errors.append(f"narration_review.json has no review for chapter {chapter}")
            continue
        story_type = str(item.get("storyType", "")).strip()
        if story_type not in STORY_TYPES:
            errors.append(
                f"Chapter {chapter} needs a valid storyType; model releases must use model-release or model-open-weight"
            )
        if story_type in MODEL_RELEASE_STORY_TYPES:
            performance_focus = item.get("performanceFocus")
            if not isinstance(performance_focus, dict):
                errors.append(f"Chapter {chapter} model-release story needs performanceFocus")
            else:
                focus_mode = str(performance_focus.get("mode", "")).strip()
                if focus_mode not in PERFORMANCE_FOCUS_MODES:
                    errors.append(
                        f"Chapter {chapter} performanceFocus.mode must be comparison or fallback"
                    )
                elif focus_mode == "comparison":
                    cue_ids = performance_focus.get("cueIds")
                    if not isinstance(cue_ids, list) or not cue_ids:
                        errors.append(
                            f"Chapter {chapter} performanceFocus comparison needs cueIds"
                        )
                    else:
                        bound_cues = [cue_by_id.get(str(cue_id)) for cue_id in cue_ids]
                        if any(cue is None for cue in bound_cues):
                            errors.append(
                                f"Chapter {chapter} performanceFocus references an unknown cue"
                            )
                        if not any(
                            isinstance(cue, dict)
                            and str(cue.get("chapter", "")) == chapter
                            and str(cue.get("visualType", "")) == "comparison"
                            for cue in bound_cues
                        ):
                            errors.append(
                                f"Chapter {chapter} performanceFocus must bind a same-chapter comparison cue"
                            )
                    if chapter not in performance_chapters:
                        errors.append(
                            f"Chapter {chapter} performanceFocus= comparison requires a comparison cue"
                        )
                    if not str(performance_focus.get("reason", "")).strip():
                        errors.append(
                            f"Chapter {chapter} performanceFocus comparison needs a selection reason"
                        )
                elif focus_mode == "fallback":
                    if not str(performance_focus.get("reason", "")).strip():
                        errors.append(
                            f"Chapter {chapter} performanceFocus fallback needs an explicit reason"
                        )
                    if not str(performance_focus.get("searchScope", "")).strip():
                        errors.append(
                            f"Chapter {chapter} performanceFocus fallback needs searchScope"
                        )
                    if chapter in performance_chapters:
                        errors.append(
                            f"Chapter {chapter} cannot mark performanceFocus=fallback while using a comparison cue"
                        )
        errors.extend(review_hook_options(chapter, item.get("hookOptions"), version=expected_version))
        mode = str(item.get("narrativeMode", "")).strip()
        if mode not in NARRATIVE_MODES:
            errors.append(f"Chapter {chapter} has invalid narrativeMode {mode!r}")
        if item.get("selectedHook") != narration[index]:
            errors.append(f"Chapter {chapter} selectedHook does not match the final narration hook")
        if not str(item.get("angle", "")).strip():
            errors.append(f"Chapter {chapter} has no news angle")
        if not str(item.get("blindRetell", "")).strip():
            errors.append(f"Chapter {chapter} has no blindRetell result")
        if expected_version >= 4:
            errors.extend(validate_editorial_selection(chapter, item.get("editorialSelection")))
        if item.get("readAloudPass") is not True:
            errors.append(f"Chapter {chapter} has not passed the read-aloud gate")
        if expected_version >= 2 and not str(item.get("readAloudNotes", "")).strip():
            errors.append(f"Chapter {chapter} needs concrete readAloudNotes, not only readAloudPass=true")
        claims = item.get("factClaims")
        if not isinstance(claims, list) or not claims:
            errors.append(f"Chapter {chapter} has no factClaims/sourceIds record")
        elif any(not isinstance(claim, dict) or not claim.get("sourceIds") for claim in claims):
            errors.append(f"Chapter {chapter} contains a fact claim without sourceIds")
        else:
            for claim in claims:
                for source_id in claim.get("sourceIds", []):
                    if str(source_id) not in source_ids:
                        errors.append(f"Chapter {chapter} fact claim references unknown sourceId {source_id!r}")

        if expected_version >= 2:
            expected_sentences = [narration[i] for i in chapter_sentence_indices.get(chapter, [])]
            sentence_reviews = item.get("sentenceReviews")
            if not isinstance(sentence_reviews, list):
                errors.append(f"Chapter {chapter} needs sentenceReviews for every spoken sentence")
                sentence_reviews = []
            review_by_sentence = {
                str(record.get("sentence", "")).strip(): record
                for record in sentence_reviews
                if isinstance(record, dict) and str(record.get("sentence", "")).strip()
            }
            if set(review_by_sentence) != set(expected_sentences):
                errors.append(
                    f"Chapter {chapter} sentenceReviews must exactly cover the final chapter narration"
                )
            for sentence in expected_sentences:
                record = review_by_sentence.get(sentence, {})
                purpose = str(record.get("purpose", "")).strip()
                if purpose not in ALLOWED_SENTENCE_PURPOSES:
                    errors.append(f"Chapter {chapter} sentence has invalid purpose {purpose!r}: {sentence!r}")
                if not str(record.get("audienceValue", "")).strip():
                    errors.append(f"Chapter {chapter} sentence has no audienceValue: {sentence!r}")
                if expected_version >= 4:
                    information_gain = str(record.get("informationGain", "")).strip()
                    if information_gain not in INFORMATION_GAIN_TYPES:
                        errors.append(
                            f"Chapter {chapter} sentence has invalid informationGain "
                            f"{information_gain!r}: {sentence!r}"
                        )
                ids = record.get("sourceIds")
                if not isinstance(ids, list) or not ids:
                    errors.append(f"Chapter {chapter} sentence has no sourceIds: {sentence!r}")
                elif any(str(source_id) not in source_ids for source_id in ids):
                    errors.append(f"Chapter {chapter} sentenceReviews reference unknown sourceIds")
                source_support = record.get("sourceSupport")
                if not isinstance(source_support, dict):
                    errors.append(
                        f"Chapter {chapter} sentence needs sourceSupport; sourceIds alone do not prove the whole sentence"
                    )
                else:
                    support_type = str(source_support.get("type", "")).strip()
                    if support_type not in SOURCE_SUPPORT_TYPES:
                        errors.append(
                            f"Chapter {chapter} sentence has invalid sourceSupport.type {support_type!r}: {sentence!r}"
                        )
                    if not str(source_support.get("basis", "")).strip():
                        errors.append(
                            f"Chapter {chapter} sentence sourceSupport needs a concrete basis: {sentence!r}"
                        )
                    if support_type == "derived" and not str(source_support.get("inference", "")).strip():
                        errors.append(
                            f"Chapter {chapter} derived sentence must state its inference: {sentence!r}"
                        )
                    if support_type == "editorial" and any(
                        term in sentence for term in ("显存", "性能", "超过", "领先", "更强", "更快", "成本")
                    ):
                        errors.append(
                            f"Chapter {chapter} sentence adds a factual/technical claim but is marked editorial: {sentence!r}"
                        )

            number_reasons = item.get("spokenNumberReasons", [])
            allowed_precise_tokens = {
                str(record.get("token", "")).replace(" ", "")
                for record in number_reasons
                if isinstance(record, dict)
                and str(record.get("token", "")).strip()
                and str(record.get("reason", "")).strip()
            }
            for sentence in expected_sentences:
                for token in PRECISE_SPEC_PATTERN.findall(sentence):
                    if token.replace(" ", "") not in allowed_precise_tokens:
                        errors.append(
                            f"Chapter {chapter} speaks unnecessary precision {token!r}; "
                            "round it for people or record why the exact value changes the story"
                        )

            if chapter in performance_chapters:
                comparison = item.get("comparisonReview")
                if not isinstance(comparison, dict):
                    errors.append(f"Chapter {chapter} needs comparisonReview for its performance comparison")
                    continue
                primary = str(comparison.get("primaryComparator", "")).strip()
                candidates = comparison.get("candidateComparators")
                if not primary:
                    errors.append(f"Chapter {chapter} comparisonReview needs primaryComparator")
                if not isinstance(candidates, list) or len(candidates) < 2:
                    errors.append(f"Chapter {chapter} must consider at least two comparator candidates")
                    candidates = []
                candidate_names: list[str] = []
                selected_names: list[str] = []
                primary_role = ""
                primary_shared_metrics = 0
                for candidate in candidates:
                    if not isinstance(candidate, dict):
                        errors.append(f"Chapter {chapter} comparator candidates must be objects")
                        continue
                    name = str(candidate.get("name", "")).strip()
                    role = str(candidate.get("role", "")).strip()
                    reason = str(candidate.get("reason", "")).strip()
                    shared_metric_count = candidate.get("sharedMetricCount")
                    if (
                        not name
                        or role not in ALLOWED_COMPARATOR_ROLES
                        or not reason
                        or not isinstance(shared_metric_count, int)
                        or shared_metric_count < 1
                    ):
                        errors.append(
                            f"Chapter {chapter} comparator candidate needs name, allowed role, "
                            "reason and positive sharedMetricCount"
                        )
                        continue
                    candidate_names.append(name)
                    if candidate.get("selected") is True:
                        selected_names.append(name)
                    if name == primary:
                        primary_role = role
                        primary_shared_metrics = shared_metric_count
                if primary not in candidate_names or selected_names != [primary]:
                    errors.append(
                        f"Chapter {chapter} must select exactly primaryComparator {primary!r} from candidates"
                    )
                bases = comparison.get("selectionBasis")
                if not isinstance(bases, list) or any(str(value) not in ALLOWED_COMPARISON_BASES for value in bases):
                    errors.append(f"Chapter {chapter} comparisonReview has invalid selectionBasis")
                    bases = []
                if "same-evidence" not in bases:
                    errors.append(f"Chapter {chapter} primary comparator must be visible in the same evidence")
                if not {"frontier-strength", "market-relevance", "current-popularity"}.intersection(bases):
                    errors.append(
                        f"Chapter {chapter} primary comparator must reflect current strength or audience recognition"
                    )
                if primary_shared_metrics < 3:
                    errors.append(
                        f"Chapter {chapter} primary comparator needs at least 3 shared metrics on the same evidence"
                    )
                if primary_role not in HEADLINE_COMPARATOR_ROLES:
                    no_frontier = comparison.get("noQualifiedFrontierOnEvidence") is True
                    exception = str(comparison.get("exceptionReason", "")).strip()
                    if not (no_frontier and exception):
                        errors.append(
                            f"Chapter {chapter} headline comparator must be a current frontier/market benchmark; "
                            "previous-generation or same-family peers are secondary"
                        )
                chapter_text = "".join(expected_sentences).lower()
                if primary and primary.lower() not in chapter_text:
                    errors.append(
                        f"Chapter {chapter} narration never names its approved primary comparator {primary!r}"
                    )
                for key in ("strongerOn", "weakerOn"):
                    value = comparison.get(key)
                    if not isinstance(value, list) or not value:
                        errors.append(f"Chapter {chapter} comparisonReview.{key} must be a non-empty list")
                if not str(comparison.get("overallLevel", "")).strip():
                    errors.append(f"Chapter {chapter} comparisonReview needs overallLevel")
                evidence_ids = comparison.get("evidenceSourceIds")
                if not isinstance(evidence_ids, list) or not evidence_ids:
                    errors.append(f"Chapter {chapter} comparisonReview needs evidenceSourceIds")
                elif any(str(source_id) not in source_ids for source_id in evidence_ids):
                    errors.append(f"Chapter {chapter} comparisonReview references unknown evidenceSourceIds")
                if comparison.get("exactScoresSpoken") is not False:
                    errors.append(
                        f"Chapter {chapter} performance narration must keep exact scores in evidence/QA"
                    )

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Review a news episode's narration before TTS.")
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    episode_dir = PROJECT_DIR / validate_date(args.date)
    content_path = episode_dir / "script" / "content.py"
    review_path = episode_dir / "data" / "narration_review.json"
    content = load_content(content_path) if content_path.is_file() else {}
    review = None
    if review_path.is_file():
        try:
            review = json.loads(review_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            print(json.dumps({"status": "failed", "errors": [str(error)]}, ensure_ascii=False))
            raise SystemExit(1)
    errors = check_narration(content, review)
    payload = {"date": args.date, "status": "passed" if not errors else "failed", "errors": errors}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    raise SystemExit(0 if not errors else 1)


if __name__ == "__main__":
    main()
