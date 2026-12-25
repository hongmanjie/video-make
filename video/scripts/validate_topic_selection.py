"""Validate the final topic ranking and daily X-watchlist coverage record."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from episode_paths import PROJECT_DIR, validate_date
from user_x_materials import POLICY, POLICY_START_DATE, is_user_x_source
from research_x_materials import PACK_POLICY, X_HOSTS, is_research_x_source, canonical_post
from selected_x_materials import selected as is_selected_x_source


TOPIC_SELECTION_POLICY_START_DATE = "2026-08-27"
TOPIC_SELECTION_VERSION = 3
ALLOWED_CANDIDATE_STATUSES = {"selected", "background", "dropped"}
ALLOWED_WATCH_DECISIONS = {
    "selected",
    "reviewed-no-relevant-post",
    "reviewed-not-used",
}


def load_content(path: Path) -> dict[str, Any]:
    namespace: dict[str, Any] = {"__file__": str(path)}
    try:
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    except (OSError, SyntaxError) as error:
        raise ValueError(f"Cannot load {path}: {error}") from error
    return namespace


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"Cannot parse {path}: {error}") from error


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _list(value: Any) -> list[Any] | None:
    return value if isinstance(value, list) else None


def _source_is_x(source: dict[str, Any]) -> bool:
    urls = [
        source.get(key)
        for key in ("url", "source_id_url", "source_url", "sourceUrl", "captureUrl", "assetUrl")
        if isinstance(source.get(key), str)
    ]
    return any(
        (urlparse(url).hostname or "").lower()
        in X_HOSTS
        for url in urls
    )


def configured_watchlist() -> dict[str, dict[str, Any]]:
    path = PROJECT_DIR / "references" / "x-account-watchlist.json"
    try:
        payload = load_json(path)
    except ValueError:
        return {}
    accounts = payload.get("accounts", []) if isinstance(payload, dict) else []
    return {
        str(account.get("key")): account
        for account in accounts
        if isinstance(account, dict) and _text(account.get("key"))
    }


def check_topic_selection(
    content: dict[str, Any], review: Any, *, episode_date: str | None = None
) -> list[str]:
    if episode_date and episode_date < TOPIC_SELECTION_POLICY_START_DATE:
        return []

    errors: list[str] = []
    if not isinstance(review, dict):
        return ["Missing data/topic_selection.json"]

    expected_version = int(content.get("TOPIC_SELECTION_VERSION", TOPIC_SELECTION_VERSION))
    if review.get("version") != expected_version:
        errors.append(
            f"topic_selection.json must use version {expected_version}; found {review.get('version')!r}"
        )
    if review.get("status") != "passed":
        errors.append("topic_selection.json status is not passed")
    if not _text(review.get("checkedAt")):
        errors.append("topic_selection.json checkedAt is required")
    if not _text(review.get("materialPack")):
        errors.append("topic_selection.json materialPack is required")

    radar = review.get("radarFollowUp")
    if not isinstance(radar, dict) or radar.get("checked") is not True:
        errors.append("topic_selection.json radarFollowUp.checked must be true")
    elif not _text(radar.get("result")):
        errors.append("topic_selection.json radarFollowUp.result is required")

    ranking = review.get("rankingPolicy")
    if not isinstance(ranking, dict):
        errors.append("topic_selection.json rankingPolicy is required")
    else:
        if not _text(ranking.get("directUserFirst")):
            errors.append("rankingPolicy.directUserFirst must state the direct-user priority")
        if not _text(ranking.get("applied")):
            errors.append("rankingPolicy.applied must explain the final order")

    candidates = review.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        errors.append("topic_selection.json candidates must be a non-empty array")
    else:
        for index, candidate in enumerate(candidates):
            if not isinstance(candidate, dict):
                errors.append(f"candidates[{index}] must be an object")
                continue
            if not _text(candidate.get("topic")):
                errors.append(f"candidates[{index}].topic is required")
            if candidate.get("status") not in ALLOWED_CANDIDATE_STATUSES:
                errors.append(f"candidates[{index}].status is invalid")
            if not _text(candidate.get("reason")):
                errors.append(f"candidates[{index}].reason is required")

    selected_stories = review.get("selectedStories")
    if not isinstance(selected_stories, list) or not 1 <= len(selected_stories) <= 5:
        errors.append("selectedStories must contain 1–5 final topics")
    else:
        priorities: list[int] = []
        for index, story in enumerate(selected_stories):
            if not isinstance(story, dict):
                errors.append(f"selectedStories[{index}] must be an object")
                continue
            if not _text(story.get("topic")):
                errors.append(f"selectedStories[{index}].topic is required")
            if not _text(story.get("whyFirst")) and not _text(story.get("reason")):
                errors.append(f"selectedStories[{index}] needs whyFirst/reason")
            priority = story.get("priority", index + 1)
            if not isinstance(priority, int) or priority < 1:
                errors.append(f"selectedStories[{index}].priority must be a positive integer")
            else:
                priorities.append(priority)
        if priorities and priorities != sorted(priorities):
            errors.append("selectedStories priorities must follow final order")

    if int(content.get("EDITORIAL_SELECTION_POLICY_VERSION", 0)) >= 1:
        from editorial_selection import validate_selection_claims
        errors.extend(validate_selection_claims(review, content))

    if review.get("materialPackWorkflowId") == "independent-daily-v2":
        if not episode_date:
            errors.append("Independent pack review needs the actual episode directory")
        else:
            from material_pack_intake import validate_review
            errors.extend(validate_review(PROJECT_DIR / validate_date(episode_date), review))

    if (episode_date and episode_date >= POLICY_START_DATE) or review.get("xSourcePolicy") in {POLICY, PACK_POLICY}:
        errors.extend(check_user_screenshot_selection(content, review))
        return errors

    watchlist = review.get("watchlistReview")
    if not isinstance(watchlist, dict):
        errors.append("watchlistReview is required; X account coverage cannot be implicit")
        return errors
    if watchlist.get("status") != "passed":
        errors.append("watchlistReview.status is not passed")
    if _text(watchlist.get("watchlistFile")) != "references/x-account-watchlist.json":
        errors.append("watchlistReview.watchlistFile must point to the project watchlist")
    if not _text(watchlist.get("checkedAt")):
        errors.append("watchlistReview.checkedAt is required")
    minimum_accounts = watchlist.get("minimumAccountsChecked", 3)
    if not isinstance(minimum_accounts, int) or minimum_accounts < 3:
        errors.append("watchlistReview.minimumAccountsChecked must be at least 3")
        minimum_accounts = 3
    accounts = watchlist.get("accounts")
    if not isinstance(accounts, list) or len(accounts) < minimum_accounts:
        errors.append(
            f"watchlistReview.accounts must record at least {minimum_accounts} checked accounts"
        )
        accounts = []

    source_records = {
        str(item.get("source_id") or item.get("sourceId")): item
        for item in content.get("SOURCES", [])
        if isinstance(item, dict) and (item.get("source_id") or item.get("sourceId"))
    }
    cue_defs = [item for item in content.get("CUE_DEFS", []) if isinstance(item, dict)]
    configured_accounts = configured_watchlist()
    cue_source_ids = {
        str(source_id)
        for cue in cue_defs
        for source_id in (cue.get("sourceIds", []) if isinstance(cue.get("sourceIds", []), list) else [])
    }
    selected_watchlist_ids: set[str] = set()
    seen_account_keys: set[str] = set()
    for index, account in enumerate(accounts):
        if not isinstance(account, dict):
            errors.append(f"watchlistReview.accounts[{index}] must be an object")
            continue
        if not _text(account.get("displayName")) and not _text(account.get("name")):
            errors.append(f"watchlistReview.accounts[{index}] needs displayName")
        account_key = _text(account.get("watchlistKey") or account.get("key"))
        if account_key not in configured_accounts:
            errors.append(
                f"watchlistReview.accounts[{index}] must name a key from references/x-account-watchlist.json"
            )
        elif account_key in seen_account_keys:
            errors.append(f"watchlistReview.accounts[{index}] repeats watchlist key {account_key!r}")
        seen_account_keys.add(account_key)
        if not _text(account.get("handle")):
            errors.append(f"watchlistReview.accounts[{index}].handle must be recorded after live verification")
        elif not _text(account.get("handle")).startswith("@"):
            errors.append(f"watchlistReview.accounts[{index}].handle must start with @")
        if account.get("identityVerified") is not True:
            errors.append(f"watchlistReview.accounts[{index}].identityVerified must be true")
        posts_checked = account.get("postsChecked")
        if not isinstance(posts_checked, int) or posts_checked < 1:
            errors.append(f"watchlistReview.accounts[{index}].postsChecked must be at least 1")
        reviewed_urls = account.get("reviewedPostUrls", account.get("postUrls"))
        queries = account.get("searchQueries")
        if not isinstance(reviewed_urls, list) and not isinstance(queries, list):
            errors.append(
                f"watchlistReview.accounts[{index}] needs reviewedPostUrls or searchQueries"
            )
        elif (isinstance(reviewed_urls, list) and not reviewed_urls) and (
            not isinstance(queries, list) or not queries
        ):
            errors.append(
                f"watchlistReview.accounts[{index}] reviewedPostUrls/searchQueries cannot both be empty"
            )
        if isinstance(reviewed_urls, list):
            for url_index, url in enumerate(reviewed_urls):
                if not isinstance(url, str) or not url.startswith(("https://", "http://")):
                    errors.append(
                        f"watchlistReview.accounts[{index}].reviewedPostUrls[{url_index}] must be an http(s) URL"
                    )
        if isinstance(queries, list):
            for query_index, query in enumerate(queries):
                if not _text(query):
                    errors.append(
                        f"watchlistReview.accounts[{index}].searchQueries[{query_index}] must be non-empty"
                    )
        candidates_for_account = account.get("candidateSourceIds", account.get("relevantCandidateSourceIds", []))
        selected_for_account = account.get("selectedSourceIds", [])
        if not isinstance(candidates_for_account, list) or not isinstance(selected_for_account, list):
            errors.append(f"watchlistReview.accounts[{index}] candidate/selected source IDs must be arrays")
            candidates_for_account = []
            selected_for_account = []
        candidate_ids: list[str] = []
        selected_ids: list[str] = []
        for field_name, values, destination in (
            ("candidateSourceIds", candidates_for_account, candidate_ids),
            ("selectedSourceIds", selected_for_account, selected_ids),
        ):
            for source_index, value in enumerate(values):
                if not isinstance(value, str) or not value.strip():
                    errors.append(
                        f"watchlistReview.accounts[{index}].{field_name}[{source_index}] must be a non-empty source ID"
                    )
                else:
                    destination.append(value.strip())
        if not set(selected_ids).issubset(set(candidate_ids)):
            errors.append(
                f"watchlistReview.accounts[{index}] selectedSourceIds must come from candidateSourceIds"
            )
        decision = account.get("decision")
        if decision not in ALLOWED_WATCH_DECISIONS:
            errors.append(f"watchlistReview.accounts[{index}].decision is invalid")
        elif not candidate_ids and decision != "reviewed-no-relevant-post":
            errors.append(
                f"watchlistReview.accounts[{index}] with no candidates must use reviewed-no-relevant-post"
            )
        elif selected_ids and decision != "selected":
            errors.append(
                f"watchlistReview.accounts[{index}] with selected sources must use decision=selected"
            )
        elif candidate_ids and not selected_ids and decision != "reviewed-not-used":
            errors.append(
                f"watchlistReview.accounts[{index}] needs decision=reviewed-not-used when candidates are not selected"
            )
        if candidate_ids and not selected_ids and not _text(account.get("reason")):
            errors.append(
                f"watchlistReview.accounts[{index}] found candidates but needs a reason when none is selected"
            )
        if not candidate_ids and not _text(account.get("noRelevantReason") or account.get("reason")):
            errors.append(
                f"watchlistReview.accounts[{index}] needs a reason when no relevant post was found"
            )
        for source_key in sorted(set(candidate_ids + selected_ids)):
            if source_key not in source_records:
                errors.append(f"watchlistReview.accounts[{index}] references unknown sourceId {source_key!r}")
            elif not _source_is_x(source_records[source_key]):
                errors.append(
                    f"watchlistReview.accounts[{index}] sourceId {source_key!r} is not an X source"
                )
        selected_watchlist_ids.update(selected_ids)

    declared_selected = watchlist.get("selectedWatchlistSourceIds", [])
    if not isinstance(declared_selected, list):
        errors.append("watchlistReview.selectedWatchlistSourceIds must be an array")
        declared_selected = []
    if set(str(item) for item in declared_selected) != selected_watchlist_ids:
        errors.append("watchlistReview.selectedWatchlistSourceIds must equal the account selections")

    for source_id in sorted(selected_watchlist_ids):
        source = source_records.get(source_id, {})
        if not _source_is_x(source):
            errors.append(f"Selected watchlist source {source_id} is not an X source")
        if source_id not in cue_source_ids:
            errors.append(f"Selected watchlist source {source_id} is not used by any final cue")

    return errors


def check_user_screenshot_selection(content: dict, review: dict) -> list[str]:
    errors: list[str] = []
    policy = review.get("xSourcePolicy")
    if policy not in {POLICY, PACK_POLICY}:
        errors.append("xSourcePolicy must record the supplied-image or material-pack-only route")
    watch = review.get("watchlistReview", {})
    if not isinstance(watch, dict) or watch.get("status") != "not-required" or watch.get("reason") != policy:
        errors.append("watchlistReview must record not-required with the actual material policy; the producer does not search X")
    elif watch.get("accounts", []) or watch.get("minimumAccountsChecked", 0) != 0:
        errors.append("user-supplied-only must not fabricate live watchlist checks")
    sources = {str(s.get("source_id") or s.get("sourceId")): s for s in content.get("SOURCES", []) if isinstance(s, dict)}
    supplied = any(is_user_x_source(s) for s in sources.values())
    receipt_review = review.get("userScreenshotReview") or {}
    has_supplied_items = bool(receipt_review.get('items')) if isinstance(receipt_review,dict) else False
    if (supplied or has_supplied_items) and (not isinstance(receipt_review, dict) or receipt_review.get("status") != "passed" or not _text(receipt_review.get("checkedAt"))):
        return errors + ["userScreenshotReview requires actual image review status and checkedAt"]
    items = receipt_review.get("items", []) if isinstance(receipt_review,dict) else []
    if not isinstance(items, list):
        return errors + ["userScreenshotReview.items must be an array (empty when no X screenshots were supplied)"]
    used = {sid for c in content.get("CUE_DEFS", []) if isinstance(c, dict) for sid in c.get("sourceIds", [])}
    seen: set[str] = set()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"userScreenshotReview.items[{index}] must be an object")
            continue
        sid = _text(item.get("screenshotId"))
        if not sid or sid in seen:
            errors.append(f"userScreenshotReview.items[{index}] needs a unique screenshotId")
        seen.add(sid)
        if item.get("decision") not in {"selected", "deferred", "duplicate", "outdated", "not-used"} or not _text(item.get("reason")):
            errors.append(f"userScreenshotReview.items[{index}] needs an actual selection decision and reason")
        source_id = item.get("sourceId")
        if item.get("decision") == "selected":
            source = sources.get(source_id, {})
            if not is_user_x_source(source) or source.get("screenshotId") != sid or source_id not in used:
                errors.append(f"Selected screenshot {sid} must match an actual source used by final cues")
    selected = {item.get("sourceId") for item in items if isinstance(item, dict) and item.get("decision") == "selected"}
    research_sources = {sid: source for sid, source in sources.items() if is_research_x_source(source)}
    research_selected: set[str] = set()
    if research_sources:
        capture_review = review.get("researchScreenshotReview")
        if policy != PACK_POLICY:
            errors.append("Research captures require material-pack-only; do not impersonate a user-supplied image")
        if not isinstance(capture_review, dict) or capture_review.get("status") != "passed" or not _text(capture_review.get("checkedAt")):
            errors.append("researchScreenshotReview requires actual retained-image review and checkedAt")
        else:
            captures = capture_review.get("items")
            if not isinstance(captures, list):
                errors.append("researchScreenshotReview.items must be an array")
                captures = []
            seen_captures: set[str] = set()
            for index, capture in enumerate(captures):
                if not isinstance(capture, dict):
                    errors.append(f"researchScreenshotReview.items[{index}] must be an object")
                    continue
                screenshot_id = _text(capture.get("screenshotId"))
                if not screenshot_id or screenshot_id in seen_captures or screenshot_id in seen:
                    errors.append(f"researchScreenshotReview.items[{index}] needs a distinct screenshotId")
                seen_captures.add(screenshot_id)
                if capture.get("decision") not in {"selected", "deferred", "duplicate", "outdated", "not-used"} or not _text(capture.get("reason")):
                    errors.append(f"researchScreenshotReview.items[{index}] needs an actual decision and reason")
                if capture.get("decision") == "selected":
                    source_id = capture.get("sourceId")
                    source = research_sources.get(source_id, {})
                    if source.get("screenshotId") != screenshot_id or source_id not in used or canonical_post(source.get("url")) is None:
                        errors.append(f"Selected research capture {screenshot_id} must match the exact original source used by cues")
                    research_selected.add(source_id)
    for source_id, source in sources.items():
        if is_selected_x_source(source):
            if canonical_post(source.get('url')) is None or not isinstance(source.get('selectedXCapture'),dict) or not source['selectedXCapture'].get('receiptFile'):
                errors.append(f'Selected original X source {source_id}: keep the exact already selected post URL and real capture receipt; do not scan accounts or invent a user upload')
            continue
        if source.get("sourceOrigin") == "research-x-api":
            from editorial_selection import api_text_errors
            errors.extend(f"API fact source {source_id}: {error}" for error in
                          api_text_errors(source, source.get("claimStatus")))
            if source.get("verificationBasis") != "third-party-api-text" or source.get("sourceUse") != "fact-attribution-only":
                errors.append(f"API fact source {source_id} must retain its text-only attribution role")
            for cue in content.get("CUE_DEFS", []):
                evidence = cue.get("evidence", {}) if isinstance(cue, dict) else {}
                if isinstance(evidence, dict) and evidence.get("sourceId") == source_id:
                    errors.append(f"API fact source {source_id} is not a visual screenshot; use a genuine visual source")
            continue
        if is_research_x_source(source):
            if not _text(source.get("screenshotId")) or canonical_post(source.get("url")) is None:
                errors.append(f"Research X source {source_id} needs a capture receipt and exact post URL")
            if source_id in used and source_id not in research_selected:
                errors.append(f"Research X source {source_id} is used without a selected capture review")
            continue
        if not (_source_is_x(source) or is_user_x_source(source)):
            continue
        if not is_user_x_source(source) or not _text(source.get("screenshotId")):
            errors.append(f"X source {source_id} must come from a supplied screenshot receipt")
        if source_id in used and source_id not in selected:
            errors.append(f"X source {source_id} is used without a selected screenshot review")
    return errors


def check_episode(episode_dir: Path) -> dict[str, Any]:
    if episode_dir.name < TOPIC_SELECTION_POLICY_START_DATE:
        return {
            "episodeDate": episode_dir.name,
            "status": "passed",
            "legacyExempt": True,
            "errors": [],
        }
    try:
        content = load_content(episode_dir / "script" / "content.py")
        review = load_json(episode_dir / "data" / "topic_selection.json")
    except ValueError as error:
        return {"episodeDate": episode_dir.name, "status": "failed", "errors": [str(error)]}
    errors = check_topic_selection(content, review, episode_date=episode_dir.name)
    return {
        "episodeDate": episode_dir.name,
        "status": "failed" if errors else "passed",
        "legacyExempt": False,
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate topic ranking and X watchlist coverage.")
    parser.add_argument("--date", required=True, help="Episode date in YYYY-MM-DD format")
    args = parser.parse_args()
    result = check_episode(PROJECT_DIR / validate_date(args.date))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["status"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()

