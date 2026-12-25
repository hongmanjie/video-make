"""Check actual topic-scoped motion discovery before draft/TTS and its use later.

Only new episodes opt in. The existing visual story plan and acquisition receipts
remain the record; this never downloads media or grants perceptual approval.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from targeted_x import post_id

POLICY = "topic-motion-search-v1"
ACTIVE_POLICY = "topic-motion-search-v2"
MOTION_KINDS = {"video", "animated-image", "player-or-interactive"}
MOTION_CHOICES = {"original-video", "interaction-recording"}
VIDEO_SUFFIXES = {".mp4", ".webm", ".mov", ".m4v", ".mkv"}
X_HOSTS = {"x.com", "www.x.com", "twitter.com", "www.twitter.com", "mobile.twitter.com"}
PREFIX = "Topic video search: "


def local(root: Path, name: str) -> Path:
    if not isinstance(name, str) or not name or Path(name).is_absolute():
        raise ValueError("use a relative file inside the episode")
    result = (root / name).resolve()
    if not result.is_relative_to(root.resolve()) or not result.is_file():
        raise ValueError(f"missing/outside-episode file: {name}")
    return result


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def receipt(episode: Path, name: str) -> dict:
    path = local(episode, name)
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict) or not value.get("sourceUrl"):
        raise ValueError(f"{name}: bind the actual inspected sourceUrl")
    status = value.get("status")
    if status in {"inspected", "failed"}:
        if status == "failed" and not value.get("error"):
            raise ValueError(f"{name}: preserve the actual access/download error")
        if value.get("snapshotFile"):
            raw = local(path.parent, value["snapshotFile"])
            if digest(raw) != str(value.get("snapshotSha256", "")).lower():
                raise ValueError(f"{name}: source snapshot hash changed")
        elif status != "failed":
            raise ValueError(f"{name}: attach the actual source snapshot, not a search assertion")
        for extra in value.get("additionalSnapshots", []):
            if digest(local(path.parent, extra["snapshotFile"])) != str(extra.get("snapshotSha256", "")).lower():
                raise ValueError(f"{name}: alternate source snapshot hash changed")
        candidates = value.get("candidates", [])
        if not isinstance(candidates, list) or any(not isinstance(c, dict) or not c.get("url") for c in candidates):
            raise ValueError(f"{name}: invalid actual candidates[]")
    elif status in {"downloaded", "recorded", "user-provided"}:
        # acquire_video.py writes an absolute file; hand-registered receipts can
        # instead use an episode-relative asset. Both must resolve inside it.
        asset = value.get("file") or value.get("asset") or value.get("output")
        if not isinstance(asset, str) or not asset:
            raise ValueError(f"{name}: completed acquisition needs its actual file/asset")
        target = (episode / asset).resolve()
        if not target.is_relative_to(episode.resolve()) or not target.is_file() or target.suffix.lower() not in VIDEO_SUFFIXES:
            raise ValueError(f"{name}: completed motion file is missing/outside the episode")
        if digest(target) != str(value.get("sha256", "")).lower():
            raise ValueError(f"{name}: acquired video hash changed")
        candidates = [{"kind": "video", "url": value["sourceUrl"]}]
    else:
        raise ValueError(f"{name}: metadata-only/pending is not completed discovery or an actual failure")
    return {**value, "candidates": candidates}


def plan_data(episode: Path, content: dict, plan: dict | None) -> dict:
    if plan is None:
        plan = json.loads(local(episode, content.get("VISUAL_STORY_PLAN_FILE", "data/visual_story_plan.json")).read_text(encoding="utf-8-sig"))
    if not isinstance(plan, dict):
        raise ValueError("prepare the existing visual story plan")
    return plan


def supplemental_routes(episode, search):
    """Read actual observations for image and motion discovery on the same plan."""
    extra = search.get("supplemental") or {}
    if not isinstance(extra, dict):
        raise ValueError("motionSearch.supplemental must contain image and video routes")
    routes = {}
    for kind in ("image", "video"):
        route = extra.get(kind, {})
        if not isinstance(route, dict):
            raise ValueError(f"supplemental {kind} must be an object")
        names, choices = route.get("receiptFiles"), route.get("selected")
        if (not isinstance(names, list) or not names or any(not isinstance(name, str) or not name for name in names) or
                not isinstance(choices, list) or
                not isinstance(route.get("reason"), str) or not route["reason"].strip()):
            raise ValueError(f"supplemental {kind} needs actual receiptFiles, selected[] and a concrete reason")
        records = [receipt(episode, name) for name in dict.fromkeys(names)]
        for record in records:
            if not isinstance(record["sourceUrl"], str):
                raise ValueError(f"supplemental {kind} observations need the actual web source URL")
            source = urlsplit(record["sourceUrl"])
            if source.scheme not in ("http", "https") or not source.hostname:
                raise ValueError(f"supplemental {kind} observations need the actual web source URL")
            if source.hostname in X_HOSTS and not post_id(record["sourceUrl"]):
                raise ValueError(f"supplemental {kind} must inspect an exact X post, not a profile or search page")
            if record["status"] == "failed" and not record.get("snapshotFile"):
                raise ValueError(f"supplemental {kind} failed discovery needs its saved failure snapshot")
        if kind == "image":
            # A source-code file can support a claim, but doesn't replace visual
            # research on the product, project homepage, README or official demo.
            if all(is_code_file(record["sourceUrl"]) for record in records):
                raise ValueError("supplemental image research needs an actual page or image beyond the GitHub code file")
        urls = {record["sourceUrl"] for record in records if record["status"] != "failed"}
        urls.update(candidate["url"] for record in records if record["status"] != "failed"
                    for candidate in record["candidates"] if candidate.get("kind") in
                    (MOTION_KINDS if kind == "video" else {"image"}))
        for choice in choices:
            if (not isinstance(choice, dict) or not isinstance(choice.get("cueId"), str) or
                    not choice["cueId"].strip() or not isinstance(choice.get("sourceUrl"), str) or
                    choice["sourceUrl"] not in urls):
                raise ValueError(f"supplemental {kind} choices must bind a cueId and an actually observed sourceUrl")
        if all(record["status"] == "failed" and urlsplit(record["sourceUrl"]).hostname in X_HOSTS for record in records):
            raise ValueError(f"supplemental {kind}: after X access failures, inspect a relevant website, repository, release or real demo")
        routes[kind] = (names, choices, records)
    image_sources = {record["sourceUrl"] for record in routes["image"][2]}
    motion_records = routes["video"][2]
    if not any((record["sourceUrl"] not in image_sources and not is_code_file(record["sourceUrl"])) or
               any(candidate.get("kind") in MOTION_KINDS for candidate in record["candidates"])
               for record in motion_records):
        raise ValueError("check a relevant launch, real demo or recordable page for motion beyond a still-source observation")
    return routes


def is_code_file(url):
    parts = urlsplit(url)
    path = parts.path.strip("/").split("/")
    if path[-1].lower().endswith((".md", ".mdx", ".rst")):
        return False  # the project documentation can be shown as a page
    return (parts.hostname == "raw.githubusercontent.com" or
            parts.hostname in {"github.com", "www.github.com"} and len(path) > 3 and path[2] in {"blob", "raw"})


def check_search(episode: Path, content: dict, plan: dict | None = None) -> list[str]:
    from x_source_framing import required
    policy = content.get("MOTION_SEARCH_POLICY")
    if required(episode, content) and policy != ACTIVE_POLICY:
        return [PREFIX + f"the current episode scaffold requires MOTION_SEARCH_POLICY={ACTIVE_POLICY!r}"]
    if not policy:
        return []
    if policy not in (POLICY, ACTIVE_POLICY):
        return [PREFIX + "unsupported MOTION_SEARCH_POLICY"]
    try:
        search = plan_data(episode, content, plan).get("motionSearch")
        if not isinstance(search, dict) or not str(search.get("conclusion", "")).strip():
            raise ValueError("before the first draft, inspect topic videos/X attachments/real page opportunities and record motionSearch.conclusion in the existing plan")
        names = search.get("receiptFiles")
        if not isinstance(names, list) or not names or any(not isinstance(n, str) or not n for n in names):
            raise ValueError("attach actual motionSearch.receiptFiles; screenshots or 'will search later' do not complete discovery")
        for name in dict.fromkeys(names):
            receipt(episode, name)
        if policy == ACTIVE_POLICY:
            queries = search.get("queries")
            if not isinstance(queries, list) or not queries or any(not isinstance(q, str) or not q.strip() for q in queries):
                raise ValueError("record the actual topic search terms used")
            supplemental_routes(episode, search)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return [PREFIX + str(exc) + ". See references/topic-visual-production.md; production AI completes this internally."]
    return []


def context_search_suggestions(episode: Path, content: dict) -> list[str]:
    """Surface another search route before settling on an all-still sequence."""
    if content.get("MOTION_SEARCH_POLICY") != ACTIVE_POLICY:
        return []
    try:
        plan = plan_data(episode, content, None)
        video = plan["motionSearch"]["supplemental"]["video"]
        if not isinstance(video, dict) or video.get("selected"):
            return []
    except (OSError, ValueError, TypeError, KeyError):
        return []  # The existing discovery check reports malformed or missing plans.

    segment_rows = plan.get("segments")
    segments = [s for s in segment_rows if isinstance(s, dict)] if isinstance(segment_rows, list) else []
    if any((s.get("sourceMediaReview") or {}).get("choice") == "original-video"
           for s in segments if isinstance(s.get("sourceMediaReview"), dict)):
        return []
    names = video.get("contextReceiptFiles")
    receipt_files = video.get("receiptFiles")
    reason = video.get("whyNotMotion")
    if isinstance(names, list) and isinstance(receipt_files, list) and isinstance(reason, str) and reason.strip():
        for name in names:
            if not isinstance(name, str) or name not in receipt_files:
                continue
            try:
                checked = receipt(episode, name)
            except (OSError, ValueError, TypeError, KeyError):
                continue
            if checked["status"] != "failed" or checked.get("snapshotFile"):
                return []

    cues = [cue for s in segments if s.get("intent") == "context" and isinstance(s.get("cueIds"), list)
            for cue in s["cueIds"] if isinstance(cue, str)]
    spans = f"优先看这些背景段落（{'、'.join(dict.fromkeys(cues[:6]))}）。" if cues else ""
    return [
        "动态补片还可继续找。先把铺垫、行业背景或转折留给同题画面，再给数字、原话和本次动作配准确证据。"
        "可按发布方、产品家族、前代演示、相关硬件或实际使用场景搜索，也可查确切 X 帖和可信创作者的片段。"
        "看片后选一个可以连续讲的片段，登记为 context。实查仍不合适时，在 video.contextReceiptFiles "
        "引用已登记的回执，并写清候选为何用不上即可。" + spans
    ]


def check_choices(episode: Path, content: dict, plan: dict, cues: list[dict] | None = None) -> list[str]:
    errors = check_search(episode, content, plan)
    if not content.get("MOTION_SEARCH_POLICY") or errors:
        return errors
    segments = plan.get("segments", [])
    reviews = [(s, s.get("sourceMediaReview", {})) for s in segments if isinstance(s, dict)]
    records = {}
    names = list(plan["motionSearch"]["receiptFiles"])
    try:
        routes = supplemental_routes(episode, plan["motionSearch"]) if content["MOTION_SEARCH_POLICY"] == ACTIVE_POLICY else {}
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return [PREFIX + str(exc)]
    for extra, _, _ in routes.values():
        names.extend(extra)
    supplemental_motion = {choice["sourceUrl"] for choice in routes.get("video", ([], [], []))[1]}
    for _, review in reviews:
        if isinstance(review, dict):
            extra = review.get("receiptFiles") or []
            if not isinstance(extra, list) or any(not isinstance(n, str) or not n for n in extra):
                errors.append(PREFIX + "sourceMediaReview.receiptFiles must list actual receipt paths")
                continue
            names.extend(extra)
    for name in dict.fromkeys(names):
        try:
            records[name] = receipt(episode, name)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            errors.append(PREFIX + str(exc))
    for name, record in records.items():
        for candidate in record["candidates"]:
            if candidate.get("kind") not in MOTION_KINDS:
                continue
            url = candidate["url"]
            considered = [(s, r) for s, r in reviews if isinstance(r, dict) and (
                name in (r.get("receiptFiles") or []) or r.get("selectedUrl") in {url, record["sourceUrl"]}
                or url in (r.get("candidateRelevance") or {}))]
            used = [(s, r) for s, r in considered if r.get("choice") in MOTION_CHOICES
                    and r.get("selectedUrl") in {url, record["sourceUrl"]}]
            if not used and not supplemental_motion.intersection((url, record["sourceUrl"])) and not any(
                (r.get("candidateRelevance") or {}).get(url) in {"direct", "context", "unrelated"}
                and str(r.get("whyNotMotion", "")).strip() for _, r in considered
            ):
                errors.append(PREFIX + f"observed motion {url} is unaccounted for. Select it in sourceMediaReview or record candidateRelevance and the concrete whyNotMotion, including actual failed acquisition receipts when access failed. A userProvidedFile does not skip this check.")
    for segment, review in reviews:
        if isinstance(review, dict) and review.get("motionAvailability") == "unavailable":
            attempts = review.get("acquisitionReceiptFiles")
            if not isinstance(attempts, list) or not attempts:
                errors.append(PREFIX + "unavailable motion needs the actual failed acquisitionReceiptFiles, not just a written download-failed conclusion")
            else:
                for name in attempts:
                    try:
                        attempt = receipt(episode, name)
                        if attempt.get("status") != "failed":
                            raise ValueError("a failed acquisition needs its real failed receipt")
                        selected_sources = {r["sourceUrl"] for r in records.values()}
                        selected_sources.update(c["url"] for r in records.values() for c in r["candidates"])
                        if attempt["sourceUrl"] not in selected_sources:
                            raise ValueError("failure receipt belongs to a different source")
                    except (OSError, ValueError, TypeError, KeyError) as exc:
                        errors.append(PREFIX + str(exc))
        if not isinstance(review, dict) or review.get("choice") not in MOTION_CHOICES:
            continue
        selected = review.get("selectedUrl")
        observed = {r["sourceUrl"] for r in records.values() if any(c.get("kind") in MOTION_KINDS for c in r["candidates"])}
        observed.update(c["url"] for r in records.values() for c in r["candidates"] if c.get("kind") in MOTION_KINDS)
        if not selected or selected not in observed:
            errors.append(PREFIX + f"{segment.get('cueIds', [])}: select an actually observed motion selectedUrl; a screenshot is not a video discovery record.")
    # At render/release time use the actual built cue media, not just the plan.
    if cues is not None:
        from visual_story_policy import shots
        actual = shots(cues)
        for kind, (_, choices, observed) in routes.items():
            for choice in choices:
                chosen = choice["sourceUrl"]
                equivalents = {chosen}
                for record in observed:
                    if chosen in {candidate["url"] for candidate in record["candidates"]}:
                        equivalents.add(record["sourceUrl"])
                matches = [row["media"] for row in actual if row["cueId"] == choice["cueId"] and
                           row["media"].get("kind") == kind and
                           equivalents.intersection((row["media"].get("captureUrl"), row["media"].get("sourceUrl")))]
                if not matches:
                    errors.append(PREFIX + f"{choice['cueId']}: add the selected supplemental {kind} from {chosen} to the actual cue.")
                for media in matches:
                    try:
                        local(episode / "public", media.get("asset", ""))
                    except (OSError, ValueError, TypeError) as exc:
                        errors.append(PREFIX + str(exc))
        for segment, review in reviews:
            if not isinstance(review, dict) or review.get("choice") not in MOTION_CHOICES:
                continue
            matches = [r["media"] for r in actual if r["cueId"] in segment.get("cueIds", [])
                       and r["media"].get("kind") == "video"]
            selected = review.get("selectedUrl")
            expected = {selected} if selected else set()
            for record in records.values():
                if selected == record["sourceUrl"] or selected in {c["url"] for c in record["candidates"]}:
                    expected.add(record["sourceUrl"])
                    expected.update(c["url"] for c in record["candidates"])
            if not matches:
                errors.append(PREFIX + f"{segment.get('cueIds', [])}: plan selects motion but actual cues contain no video. Download/record and wire the clip before rendering.")
            elif not any(m.get("captureUrl") in expected or m.get("sourceUrl") in expected for m in matches):
                errors.append(PREFIX + f"{segment.get('cueIds', [])}: actual video does not match the selected source. Wire the selected clip and preserve its captureUrl/sourceUrl.")
            for media in matches:
                try:
                    local(episode / "public", media.get("asset", ""))
                except (OSError, ValueError, TypeError) as exc:
                    errors.append(PREFIX + str(exc))
    return errors
