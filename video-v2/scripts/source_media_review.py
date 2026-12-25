"""A cheap source/choice trace; no video quota or new human checkpoint."""
import hashlib
import json
from pathlib import Path


def check_early(episode: Path, content: dict) -> list[str]:
    from topic_motion_search import check_search, check_choices
    search_errors = check_search(episode, content)
    policy=content.get("SOURCE_MEDIA_DISCOVERY_POLICY")
    from chinese_evidence import LEGACY_POLICY, check_content
    language_content=content
    if policy=='selected-source-media-v2' and 'CHINESE_EVIDENCE_POLICY' not in content:
        language_content={**content,'CHINESE_EVIDENCE_POLICY':LEGACY_POLICY}
    language_errors=check_content(language_content,episode)
    if policy not in {"selected-source-media-v1","selected-source-media-v2"}:
        return language_errors + search_errors
    plan_path = episode / content.get("VISUAL_STORY_PLAN_FILE", "data/visual_story_plan.json")
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        motion_errors = check_choices(episode, content, plan) if not search_errors else search_errors
        return language_errors+motion_errors+check(episode, plan["segments"],policy=policy)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return language_errors+[f"Prepare the existing visual story plan and selected-source discovery before TTS: {exc}. Reuse one receipt per source; this is internal preparation, not user approval."]


def check(episode: Path, segments: list[dict],policy="selected-source-media-v1") -> list[str]:
    errors = []
    for n, segment in enumerate(segments, 1):
        review = segment.get("sourceMediaReview")
        prefix = f"Visual segment {n} source media: "
        if not isinstance(review, dict) or not review.get("reason") or review.get("choice") not in {"original-video", "original-image", "interaction-recording", "still-fallback", "static-proof"}:
            errors.append(prefix + "inspect the selected publication attachments, then record choice/reason and receiptFiles in the existing visual story plan. Run discover_source_media.py; no user approval is needed.")
            continue
        if review.get("extractionReceiptFile"):
            try:
                from extract_reference_media import check_extraction_review
                check_extraction_review(episode,review)
                if policy=='selected-source-media-v2':
                    from media_selection_priority import check_choice
                    errors.extend(check_choice(review,[],prefix))
            except (OSError,ValueError,KeyError,TypeError) as exc:
                errors.append(prefix+str(exc))
            continue
        if review.get("userProvidedFile"):
            try:
                original = (episode / review["userProvidedFile"]).resolve()
                if not original.is_relative_to(episode.resolve()) or hashlib.sha256(original.read_bytes()).hexdigest() != review.get("userProvidedSha256"):
                    raise ValueError("supplied original asset is missing or changed")
                if review["choice"] not in {"original-image", "static-proof", "still-fallback", "original-video"}:
                    raise ValueError("a supplied file is not evidence of a performed page interaction")
                # Unknown URLs stay unknown; a user-supplied asset needs no invented
                # source/discovery receipt. Known relevant motion still merits lookup.
                if policy=='selected-source-media-v2':
                    from media_selection_priority import check_choice
                    errors.extend(check_choice(review,[],prefix))
                continue
            except (OSError, ValueError, TypeError) as exc:
                errors.append(prefix + str(exc)); continue
        receipts = review.get("receiptFiles", [])
        if not isinstance(receipts, list) or not receipts:
            errors.append(prefix + "attach the actual bounded discovery/failure receipt; reuse one receipt across paragraphs of the same source.")
            continue
        discovered = []
        for relative in receipts:
            try:
                path = (episode / relative).resolve()
                if not path.is_relative_to(episode.resolve()): raise ValueError("receipt path leaves the episode")
                record = json.loads(path.read_text(encoding="utf-8"))
                if record.get("status") not in {"inspected", "failed"} or not record.get("sourceUrl"):
                    raise ValueError("use a discovery receipt with the real selected source URL")
                if record.get("status") == "failed" and not record.get("error"):
                    raise ValueError("a failed discovery needs its actual access error")
                snapshot = (path.parent / record["snapshotFile"]).resolve()
                if not snapshot.is_relative_to(path.parent): raise ValueError("snapshot path leaves receipt directory")
                if hashlib.sha256(snapshot.read_bytes()).hexdigest() != record.get("snapshotSha256"):
                    raise ValueError("source snapshot hash changed")
                for extra in record.get("additionalSnapshots", []):
                    extra_path = (path.parent / extra["snapshotFile"]).resolve()
                    if not extra_path.is_relative_to(path.parent) or hashlib.sha256(extra_path.read_bytes()).hexdigest() != extra.get("snapshotSha256"):
                        raise ValueError("source alternate snapshot hash changed")
                from media_selection_priority import hints
                discovered += hints(record.get("candidates", []),record['sourceUrl'])
            except (OSError, ValueError, KeyError, TypeError) as exc:
                errors.append(prefix + str(exc))
        selected = review.get("selectedUrl")
        if review["choice"] == "original-video" and not selected:
            errors.append(prefix + "select the actually observed original video URL before TTS; acquisition/trim can follow in parallel.")
        if selected and selected not in {c.get("url") for c in discovered}:
            errors.append(prefix + "selectedUrl was not actually observed in these source receipts.")
        dynamic = [c for c in discovered if c.get("kind") in {"video", "animated-image", "player-or-interactive"}]
        if dynamic and review["choice"] in {"static-proof", "still-fallback", "original-image"} and not review.get("whyNotMotion"):
            errors.append(prefix + "this source exposes dynamic media. Record why it is unrelated, unreadable, inaccessible or weaker for this exact claim; otherwise use the matching demo.")
        if policy=='selected-source-media-v2':
            from media_selection_priority import check_choice
            candidates=discovered
            observations=review.get('candidateRelevance') or {}
            for candidate in candidates:
                if candidate['url'] in observations:candidate['relevance']=observations[candidate['url']]
            errors.extend(check_choice(review,candidates,prefix))
    return errors
