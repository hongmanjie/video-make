from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType

from episode_paths import PROJECT_DIR, resolve_episode_dir
from spoken_aliases import (SPOKEN_METRICS, SPOKEN_METRICS_A, SPOKEN_METRICS_B, SpokenAliasError, effective_spoken_alias_pairs,
                            normalize_spoken_alias_pairs, speech_draft_hints, text_policy)
from verify_dbskill_lock import LOCK_FILE, load_lock, sha256, verify_lock


PROHIBITED = (
    "值得注意的是", "进一步布局", "释放信号", "从某种意义上", "可以看出",
    "无疑", "赋能", "ModelScope把", "ModelScope 把", "官方表格显示",
    "页面显示", "根据报道", "据报道",
)
SOURCE_RESIDUE = re.compile(r"(?:Hugging Face|ModelScope|官网|页面|表格).{0,8}(?:标成|写着|显示|列出)", re.I)
DECIMAL_B = re.compile(r"\b\d{1,3}\.\d+B\b", re.I)
# 泛化免责声明阻断（2026-09-02 用户规则）：像“这只是一项基准，不能代表所有任务都领先”
# “这是第三方信息，不能代表官方也是这样说的”这类不改变金额、范围、资格判断的兜底话不进旁白。
# 只有会改变判断的具体边界才允许保留。
GENERIC_DISCLAIMER = re.compile(
    r"(?:并)?不(?:能|可)?代表(?:所有|全部|一切|官方|其他)"
    r"|仅供参考"
    r"|不能(?:简单|直接)?等同"
    r"|不能一概而论"
    r"|(?:这|那)?(?:只|仅)是(?:其中)?一(?:项|份|条|张|个)(?:基准|测试|榜单|排名|数据|信息|截图|公告|结果)(?![吗呢])"
)

# dbs-ai-check 自动指纹扫描：来自 dontbesilent/dbskill 的 AI 写作特征清单（内化为自有规则）。
NOT_X_BUT_Y = re.compile(r"不是[^，。？！]{1,18}[，,]?\s*(?:而|就)是")
SOFT_CONNECTIVES = ("这意味着", "与此同时", "不可否认", "毋庸置疑", "众所周知", "简单来说", "总的来说", "说白了")
DEPTH_INFLATION_MARKERS = ("本质上", "归根结底")
ALLOWED_DURATION_PROFILES = {"quick-news", "standard-explainer", "deep-dive"}
DBSKILL_NAMES = ("dbs-hook", "dbs-ai-check", "dbs-script-flow")
USER_EDIT_LOCK_START_DATE = "2026-09-04"


def load_content(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("reviewed_topic_content", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Could not load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _canonical_narration(text: str) -> str:
    return "".join(line.strip() for line in text.splitlines() if line.strip())


def _text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest().lower()


def validate_narration_lock(
    episode_dir: Path, content: ModuleType, sentences: list[str]
) -> tuple[list[str], dict[str, object]]:
    errors: list[str] = []
    lock_path = episode_dir / str(
        getattr(content, "NARRATION_LOCK_FILE", "data/narration_lock.json")
    )
    facts: dict[str, object] = {"file": str(lock_path)}
    if not lock_path.is_file():
        return [f"Missing user narration lock: {lock_path}"], facts
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"Invalid user narration lock: {error}"], facts
    if lock.get("status") != "passed":
        errors.append("User-edited narration has not been locked.")
    if int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5 and not str(lock.get("userInstruction", "")).strip():
        errors.append("V5 narration lock must record the actual user approval instruction.")
    source = str(lock.get("source", ""))
    if source not in {"user-provided", "user-edited", "user-approved-unchanged", "user-authorized-repair"}:
        errors.append("Narration lock source must record supplied copy, user edit, unchanged approval, or explicitly authorized repair.")
    if str(getattr(content, "NARRATION_SOURCE", "")) != source:
        errors.append("content.NARRATION_SOURCE does not match the user narration lock.")

    episode_files = {
        "userFinalFile": "userFinalFileSha256",
        "aiDraftFile": "aiDraftFileSha256",
        "learningFile": "learningSha256",
    }
    if source == "user-provided":
        expected = getattr(content,"NARRATION_USER_FINAL_FILE","input/narration-user-final.txt")
        if lock.get("version") != 2 or lock.get("userFinalFile") != expected:
            errors.append("Supplied narration must bind the original final file.")
        episode_files = {"userFinalFile":"userFinalFileSha256"}
    user_text = ""
    for path_key, hash_key in episode_files.items():
        relative = str(lock.get(path_key, ""))
        path = (episode_dir / relative).resolve()
        try:
            path.relative_to(episode_dir.resolve())
        except ValueError:
            errors.append(f"Narration lock {path_key} must stay inside the episode.")
            continue
        if not path.is_file() or not path.read_text(encoding="utf-8").strip():
            errors.append(f"Narration lock file is missing or empty: {relative}")
            continue
        if sha256(path) != str(lock.get(hash_key, "")).lower():
            errors.append(f"Narration lock hash is stale: {relative}")
        if path_key == "userFinalFile":
            user_text = path.read_text(encoding="utf-8")

    # Old locks may name a retired shared example. Their actual episode files
    # and hashes above remain authoritative. New locks never export copy.
    if lock.get("version") == 2 and (lock.get("sampleFile") or lock.get("sampleSha256")):
        errors.append("A new lock cannot export a shared writing sample.")

    content_text = "".join(sentences)
    if user_text and _canonical_narration(user_text) != _canonical_narration(content_text):
        errors.append("Final narration differs from the user's locked complete text.")
    if _text_sha256(_canonical_narration(content_text)) != str(
        lock.get("narrationTextSha256", "")
    ).lower():
        errors.append("NARRATION_SENTENCES changed after user approval.")
    if int(lock.get("sentenceCount", 0) or 0) != len(sentences):
        errors.append("Narration lock sentenceCount no longer matches NARRATION_SENTENCES.")
    facts.update({"source": source, "sentenceCount": len(sentences), "status": "failed" if errors else "passed"})
    return errors, facts


def _episode_file(episode_dir: Path, value: object, field: str, errors: list[str]) -> Path | None:
    relative = str(value or "").strip()
    if not relative:
        errors.append(f"dbskill invocation {field} is required.")
        return None
    candidate = (episode_dir / relative).resolve()
    try:
        candidate.relative_to(episode_dir.resolve())
    except ValueError:
        errors.append(f"dbskill invocation {field} must point inside the episode: {relative}")
        return None
    if not candidate.is_file():
        errors.append(f"dbskill invocation {field} does not exist: {relative}")
        return None
    return candidate


def validate_dbskill_invocations(episode_dir: Path) -> tuple[list[str], dict[str, object]]:
    """Verify that all three required live Skill calls have immutable, hashed evidence."""
    errors: list[str] = []
    review_path = episode_dir / "data" / "narration_review.json"
    try:
        review = json.loads(review_path.read_text(encoding="utf-8")) if review_path.is_file() else {}
    except (OSError, json.JSONDecodeError):
        review = {}
    manifest_path = episode_dir / "data" / "dbskill_invocations.json"
    facts: dict[str, object] = {"manifest": str(manifest_path), "skills": {}}
    if not manifest_path.is_file():
        return [f"Missing required dbskill invocation manifest: {manifest_path}"], facts
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Invalid dbskill invocation manifest: {exc}"], facts
    if not isinstance(manifest, dict):
        return ["dbskill invocation manifest must be an object."], facts
    lock_errors, lock_facts = verify_lock()
    facts["lock"] = lock_facts
    errors.extend(f"dbskill lock: {error}" for error in lock_errors)
    try:
        lock = load_lock(LOCK_FILE)
    except (OSError, json.JSONDecodeError):
        lock = {}
    lock_ref = str(lock.get("ref", "")).strip().lower()
    if str(manifest.get("lockRef", "")).strip().lower() != lock_ref:
        errors.append("dbskill invocation manifest lockRef does not match dbskill-lock.json.")
    skills = manifest.get("skills")
    if not isinstance(skills, dict):
        return errors + ["dbskill invocation manifest skills must be an object."], facts
    for skill_name in DBSKILL_NAMES:
        skill_error_start = len(errors)
        item = skills.get(skill_name)
        skill_facts: dict[str, object] = {"status": "failed"}
        facts["skills"][skill_name] = skill_facts
        if not isinstance(item, dict):
            errors.append(f"Missing live dbskill invocation record: {skill_name}")
            continue
        if item.get("status") != "passed":
            errors.append(f"dbskill invocation did not pass: {skill_name}")
        check_item = review.get("dbskillChecks", {}).get(skill_name) if isinstance(review.get("dbskillChecks"), dict) else None
        if not isinstance(check_item, dict) or check_item.get("status") != item.get("status"):
            errors.append(f"dbskillChecks status does not match invocation record: {skill_name}")
        if item.get("executionMode") != "live-skill":
            errors.append(f"dbskill invocation is not marked live-skill: {skill_name}")
        if not str(item.get("invocationId", "")).strip():
            errors.append(f"dbskill invocationId is missing: {skill_name}")
        invoked_at = str(item.get("invokedAt", "")).strip()
        try:
            dt.datetime.fromisoformat(invoked_at.replace("Z", "+00:00"))
        except ValueError:
            errors.append(f"dbskill invokedAt is not an ISO timestamp: {skill_name}")
        lock_item = lock.get("skills", {}).get(skill_name, {}) if isinstance(lock, dict) else {}
        for key in ("lockRef", "skillSha256", "manifestSha256"):
            expected = str(lock_ref if key == "lockRef" else lock_item.get(key, "")).strip().lower()
            actual = str(item.get(key, "")).strip().lower()
            if not expected or actual != expected:
                errors.append(f"dbskill {skill_name} {key} does not match the lock.")
        input_path = _episode_file(episode_dir, item.get("inputFile"), "inputFile", errors)
        report_path = _episode_file(episode_dir, item.get("reportFile"), "reportFile", errors)
        if input_path is not None:
            actual_hash = sha256(input_path)
            skill_facts["inputSha256"] = actual_hash
            if actual_hash != str(item.get("inputSha256", "")).strip().lower():
                errors.append(f"dbskill {skill_name} inputSha256 does not match the evidence file.")
        if report_path is not None:
            actual_hash = sha256(report_path)
            skill_facts["reportSha256"] = actual_hash
            if actual_hash != str(item.get("reportSha256", "")).strip().lower():
                errors.append(f"dbskill {skill_name} reportSha256 does not match the evidence file.")
            if report_path.stat().st_size == 0:
                errors.append(f"dbskill {skill_name} report is empty.")
        skill_facts["status"] = "passed" if len(errors) == skill_error_start else "failed"
    if manifest.get("status") != "passed":
        errors.append("dbskill invocation manifest status is not passed.")
    facts["status"] = "failed" if errors else "passed"
    return errors, facts


def review_episode(episode_dir: Path, *, draft: bool = False) -> tuple[list[str], dict[str, object]]:
    errors: list[str] = []
    content = load_content(episode_dir / "script" / "content.py")
    modern = int(getattr(content, "EVIDENCE_POLICY_VERSION", 0)) >= 5
    sentences = [str(value).strip() for value in getattr(content, "NARRATION_SENTENCES", [])]
    cues = list(getattr(content, "CUE_DEFS", []))
    topic = getattr(content, "TOPIC", {})
    path = episode_dir / str(getattr(content, "NARRATION_REVIEW_FILE", "data/narration_review.json"))
    if not path.is_file():
        return [f"Missing narration review: {path}"], {}
    review = json.loads(path.read_text(encoding="utf-8"))
    if review.get("status") != "passed":
        errors.append("Narration review status is not passed.")
    if not sentences:
        errors.append("NARRATION_SENTENCES is empty.")
    if len(sentences) != len(cues):
        errors.append("NARRATION_SENTENCES and CUE_DEFS counts differ.")
    narration_lock_facts: dict[str, object] | None = None
    supplied = not draft and getattr(content, "NARRATION_SOURCE", "") == "user-provided"
    if supplied or (not draft and episode_dir.name >= USER_EDIT_LOCK_START_DATE):
        lock_errors, narration_lock_facts = validate_narration_lock(
            episode_dir, content, sentences
        )
        errors.extend(lock_errors)
    topic_id = str(topic.get("topicId", "")) if isinstance(topic, dict) else ""
    if not topic_id or review.get("topicId") != topic_id:
        errors.append("Narration review topicId does not match TOPIC.topicId.")

    # New episodes carry a small editorial trace so scheduled-task copy and user-provided
    # angles survive into the local QA record. Older episodes intentionally remain valid.
    editorial_brief = review.get("editorialBrief")
    editorial_review = review.get("editorialReview")
    current_editorial = int(getattr(content, "EDITORIAL_POLICY_VERSION", 1)) >= 2 or int(review.get("version", 1)) >= 2
    if current_editorial and not supplied:
        if not isinstance(editorial_review, dict) or not str(editorial_review.get("storyPlan", "")).strip():
            errors.append("Record the actual storyPlan: intended takeaway, progression, useful background and sample application.")
    has_editorial_schema = isinstance(editorial_brief, dict) or isinstance(editorial_review, dict)
    if has_editorial_schema and not supplied:
        if not isinstance(editorial_brief, dict):
            errors.append("editorialBrief must be an object when editorial metadata is present.")
        else:
            brief_file = str(editorial_brief.get("file", "")).strip()
            if not brief_file:
                errors.append("editorialBrief.file is required.")
            else:
                brief_path = (episode_dir / brief_file).resolve()
                if not brief_path.is_file() or episode_dir.resolve() not in brief_path.parents:
                    errors.append("editorialBrief.file must point to a file inside the episode.")
            owner = str(editorial_brief.get("angleOwner", "")).strip()
            if owner not in {"user", "codex"}:
                errors.append("editorialBrief.angleOwner must be user or codex.")
            if owner == "user" and not str(editorial_brief.get("humanAngle", "")).strip():
                errors.append("A user-owned angle must be recorded in editorialBrief.humanAngle.")
            if not str(editorial_brief.get("coreQuestion", "")).strip():
                errors.append("editorialBrief.coreQuestion is required.")
            profile = str(editorial_brief.get("durationProfile", "")).strip()
            if profile not in ALLOWED_DURATION_PROFILES:
                errors.append("editorialBrief.durationProfile must be quick-news, standard-explainer, or deep-dive.")
            topic_profile = str(topic.get("durationProfile", "")).strip() if isinstance(topic, dict) else ""
            if not topic_profile:
                errors.append("TOPIC.durationProfile must be set for editorial narration review.")
            elif profile != topic_profile:
                errors.append("editorialBrief.durationProfile does not match TOPIC.durationProfile.")
        if not isinstance(editorial_review, dict):
            errors.append("editorialReview must be an object when editorial metadata is present.")
        else:
            if str(editorial_review.get("voiceGuide", "")).strip() != "references/editorial-voice.md":
                errors.append("editorialReview.voiceGuide must be references/editorial-voice.md.")
            voice_path = PROJECT_DIR / "references" / "editorial-voice.md"
            if not voice_path.is_file():
                errors.append("Missing references/editorial-voice.md.")
            if modern:
                external = editorial_review.get("externalReferenceSamples", [])
                if not isinstance(external, list):
                    errors.append("editorialReview.externalReferenceSamples must be a list.")
                elif external:
                    corpus = PROJECT_DIR / "references/editorial-reference-corpus"
                    manifest = json.loads((corpus / "manifest.json").read_text(encoding="utf-8"))
                    known = {(corpus / item["file"]).resolve(): item["sha256"] for item in manifest["files"]}
                    for sample in external:
                        sample_path = (PROJECT_DIR / str(sample)).resolve()
                        if sample_path not in known or not sample_path.is_file() or sha256(sample_path).lower() != known[sample_path].lower():
                            errors.append(f"External reference sample missing, unregistered or changed: {sample}")
            if editorial_review.get("audienceTreatedAsAdult") is not True:
                errors.append("editorialReview.audienceTreatedAsAdult must be true.")
            if editorial_review.get("noUnrequestedLifeAdvice") is not True:
                errors.append("editorialReview.noUnrequestedLifeAdvice must be true.")
    fact_protections = review.get("factProtections", [])
    fact_ids = {str(item.get("factId")) for item in fact_protections if isinstance(item, dict)}
    if not fact_ids:
        errors.append("Narration review has no factProtections.")

    narration = "".join(sentences)
    fingerprint_warnings: list[str] = []
    editorial_diagnostics = fingerprint_warnings if modern else errors
    for phrase in PROHIBITED:
        if phrase.lower() in narration.lower():
            editorial_diagnostics.append(f"Review AI/source-residue wording in context: {phrase}")
    if SOURCE_RESIDUE.search(narration):
        editorial_diagnostics.append("Review source-verification wording; retain necessary attribution.")
    if GENERIC_DISCLAIMER.search(narration):
        editorial_diagnostics.append(
            "Possible generic disclaimer in narration (泛化免责声明阻断): only boundaries that "
            "change amount, scope, or eligibility judgments may be kept."
        )
    if DECIMAL_B.search(narration):
        editorial_diagnostics.append("Decimal parameter-count B notation remains in narration; use a natural alias or remove it.")

    not_x_but_y_count = len(NOT_X_BUT_Y.findall(narration))
    if not_x_but_y_count >= 3:
        editorial_diagnostics.append(
            "dbs-ai-check: '不是X而是Y' flip appears 3+ times; keep only the flip that really matters."
        )
    for marker in DEPTH_INFLATION_MARKERS:
        if marker in narration:
            fingerprint_warnings.append(f"depth-inflation marker: {marker}")
    connective_hits = [phrase for phrase in SOFT_CONNECTIVES if phrase in narration]
    if len(connective_hits) >= 2:
        fingerprint_warnings.append(f"soft connectives x{len(connective_hits)}: {connective_hits}")
    lengths = [len(sentence) for sentence in sentences]
    rhythm = {}
    if len(lengths) >= 5:
        mean_length = sum(lengths) / len(lengths)
        stdev = (sum((value - mean_length) ** 2 for value in lengths) / len(lengths)) ** 0.5
        rhythm = {"meanChars": round(mean_length, 1), "stdev": round(stdev, 1)}
        if mean_length > 0 and stdev / mean_length < 0.28:
            fingerprint_warnings.append(
                "sentence rhythm is very uniform; make one sentence clearly shorter or longer"
            )

    checks = review.get("globalChecks", {})
    required_checks = (
        "oneTopicOnly", "factsPreserved", "sourceResidueCleared", "aiToneCleared",
        "relativePerformanceOnly", "fullColdReadCompleted", "audioOnlyRetellPassed",
        "highRiskNamesPrepared",
    )
    if current_editorial:
        required_checks += ("editorialIntentPreserved", "audienceKnowledgeRespected", "uncertaintyIntegrated")
    if episode_dir.name >= "2026-08-27":
        required_checks += ("firstSentenceIndependent", "englishProperNamesOnly")
    if supplied:
        required_checks = ("oneTopicOnly", "factsPreserved", "fullColdReadCompleted",
                           "audioOnlyRetellPassed", "highRiskNamesPrepared")
    for key in required_checks:
        if not isinstance(checks, dict) or checks.get(key) is not True:
            errors.append(f"Narration global check is not true: {key}")

    comparison = review.get("comparisonReview", {})
    if isinstance(comparison, dict) and comparison.get("applicable"):
        if not comparison.get("selectedComparator") or not comparison.get("selectionReason"):
            errors.append("Applicable performance comparison lacks a selected comparator/reason.")
        if comparison.get("relativeSummaryOnly") is not True:
            errors.append("Performance narration must use relative summary only.")

    # Keep the existing report count as a diagnostic, without requiring aliases.
    high_risk_pattern = re.compile(r"[A-Za-z]+\d|\d+[A-Za-z]|\d+\.\d+|[-/]", re.I)
    risky = [sentence for sentence in sentences if high_risk_pattern.search(sentence)]
    try:
        aliases = effective_spoken_alias_pairs(content, review)
        normalize_spoken_alias_pairs(aliases)
    except SpokenAliasError as error:
        errors.append(str(error))
    if not supplied and episode_dir.name >= "2026-08-27":
        dbskill_checks = review.get("dbskillChecks", {})
        for skill_name in DBSKILL_NAMES:
            item = dbskill_checks.get(skill_name) if isinstance(dbskill_checks, dict) else None
            if not isinstance(item, dict) or item.get("status") != "passed":
                errors.append(f"Narration must pass {skill_name}.")
    invocation_facts: dict[str, object] | None = None
    invocation_config = review.get("dbskillInvocations")
    if not supplied and isinstance(invocation_config, dict) and invocation_config.get("required") is True:
        if str(invocation_config.get("file", "")).strip() != "data/dbskill_invocations.json":
            errors.append("dbskillInvocations.file must be data/dbskill_invocations.json.")
        invocation_errors, invocation_facts = validate_dbskill_invocations(episode_dir)
        errors.extend(invocation_errors)
    facts = {
        "reviewStage": "draft" if draft else "locked-narration",
        "userProvided": supplied,
        "sentences": len(sentences),
        "characters": len(narration),
        "factProtections": len(fact_ids),
        "highRiskSentences": len(risky),
        **({"speechDraftHints": speech_draft_hints(sentences)} if text_policy(content) in (SPOKEN_METRICS,SPOKEN_METRICS_A,SPOKEN_METRICS_B) else {}),
        "aiFingerprint": {
            "notXButYCount": not_x_but_y_count,
            "rhythm": rhythm,
            "warnings": fingerprint_warnings,
        },
    }
    if invocation_facts is not None:
        facts["dbskillInvocations"] = invocation_facts
    if narration_lock_facts is not None:
        facts["userNarrationLock"] = narration_lock_facts
    return errors, facts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode-dir")
    parser.add_argument("--date")
    args = parser.parse_args()
    episode_dir = resolve_episode_dir(args.episode_dir, args.date)
    from workflow_integrity import require
    require(episode_dir)
    errors, facts = review_episode(episode_dir)
    report = {"status": "failed" if errors else "passed", "errors": errors, "facts": facts}
    output = episode_dir / "qa" / "narration-gate.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
