"""Content budgets for the shared portrait board and cover layouts."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from episode_paths import PROJECT_DIR
from daily_layout import LEGACY, LANDSCAPE, geometry
from PIL import ImageFont
from functools import lru_cache

POLICY_START_DATE = "2026-09-05"


def text_units(text: str) -> float:
    return sum(1 if ord(c) > 255 else 0.92 if c in "MW@" else 0.65 for c in text)


def validate_daily_board(cues: list, profile: str = LEGACY) -> list[str]:
    if profile == LANDSCAPE:
        return validate_landscape_board(cues)
    errors: list[str] = []
    chapters: dict[str, dict] = {}
    scenes: set[str] = set()
    colors: set[str] = set()
    for cue in cues:
        if not isinstance(cue, dict):
            continue
        if cue.get("visualType") in {"intro", "outro"} or cue.get("kind") == "fixedIntro" or str(cue.get("kind", "")).lower().startswith("outro"):
            continue
        chapter = str(cue.get("chapter", ""))
        if chapter not in chapters:
            chapters[chapter] = cue
            short = str(cue.get("topicShort", "")).strip()
            blurb = str(cue.get("topicBlurb", "")).strip()
            if not short or "\n" in short or text_units(short) > 9.2:
                errors.append(f"{chapter}: topicShort must fit one large line (one or two short product words)")
            if not blurb or text_units(blurb) > 30:
                errors.append(f"{chapter}: topicBlurb needs a concise overview point, maximum 30 full-width units")
            accent = str(cue.get("accent", "")).lower()
            if not re.fullmatch(r"#[0-9a-f]{6}", accent) or accent in colors:
                errors.append(f"{chapter}: each overview topic needs a distinct hex accent")
            colors.add(accent)
        scene_key = f"{chapter}/{cue.get('sceneKey', '')}"
        if scene_key in scenes:
            continue
        scenes.add(scene_key)
        scene_title = str(cue.get("sceneTitle", "")).strip()
        lines = cue.get("sceneHeadlineLines", [])
        if not scene_title and not lines:
            errors.append(f"{scene_key}: sceneTitle must state this scene's concrete news change")
        title_text = scene_title or " ".join(str(line) for line in lines)
        if any(term in title_text for term in ("一条新闻", "两个重点", "替换标题", "这次发生了什么")):
            errors.append(f"{scene_key}: scene title is a layout placeholder, not a news headline")
        if text_units(title_text) > 28:
            errors.append(f"{scene_key}: news headline must fit two large display lines")
        blocks = cue.get("sceneBlocks", [])
        if not isinstance(blocks, list) or len(blocks) != 2:
            errors.append(f"{scene_key}: story board requires exactly two title/body blocks")
            continue
        for block in blocks:
            if not isinstance(block, dict) or not block.get("title") or not block.get("body"):
                errors.append(f"{scene_key}: block needs title and body")
            elif text_units(str(block["title"])) > 19 or text_units(str(block["body"])) > 54:
                errors.append(f"{scene_key}: shorten the block copy for portrait readability; do not shrink the font")
    if not 1 <= len(chapters) <= 5:
        errors.append("Portrait overview supports 1-5 topics; prioritize 3-5 and never pad a quiet news day")
    return errors


@lru_cache(maxsize=8)
def _font(size: int, headline: bool = False):
    path = PROJECT_DIR / "references/fonts/SmileySans-Oblique.woff2" if headline else Path("C:/Windows/Fonts/msyhbd.ttc")
    return ImageFont.truetype(str(path), size)


def measured_lines(text: str, size: int, width: float) -> int:
    # CSS wraps Chinese at character boundaries and keeps ASCII tokens intact.
    tokens = re.findall(r"[A-Za-z0-9]+(?:[._+/-][A-Za-z0-9]+)*|.", text)
    rows, current = 1, ""
    for token in tokens:
        if _font(size).getlength(token) > width:
            return 999
        if current and _font(size).getlength(current + token) > width:
            rows, current = rows + 1, token
        else:
            current += token
    return rows


def validate_landscape_board(cues: list) -> list[str]:
    errors, chapters, scenes = [], {}, set()
    layout = geometry(LANDSCAPE)
    stories = [c for c in cues if isinstance(c, dict) and c.get("visualType") not in {"intro", "outro"}
               and c.get("kind") != "fixedIntro" and not str(c.get("kind", "")).lower().startswith("outro")]
    for cue in stories:
        chapter = str(cue.get("chapter", ""))
        chapters.setdefault(chapter, cue)
    if not 1 <= len(chapters) <= 5 or "" in chapters:
        errors.append("Landscape daily supports 1-5 named topics; do not pad a quiet day")
    nav_width = (layout["contentWidth"] - 16 * max(0, len(chapters) - 1)) / max(1, len(chapters)) - 82
    colors = set()
    for chapter, cue in chapters.items():
        short = str(cue.get("topicShort", "")).strip()
        if not short or "\n" in short or _font(27).getlength(short) > nav_width:
            errors.append(f"{chapter}: topicShort overflows the horizontal chapter navigation")
        if not str(cue.get("topicBlurb", "")).strip():
            errors.append(f"{chapter}: record the actual news change in topicBlurb")
        accent = str(cue.get("accent", "")).lower()
        if not re.fullmatch(r"#[0-9a-f]{6}", accent) or accent in colors:
            errors.append(f"{chapter}: use a distinct hex accent")
        colors.add(accent)
    for cue in stories:
        key = (cue.get("chapter"), cue.get("sceneKey"))
        if key in scenes:
            continue
        scenes.add(key)
        title = str(cue.get("sceneTitle", "")).strip()
        headline = cue.get("sceneHeadlineLines", cue.get("headlineLines"))
        if not title or any(t in title for t in ("一条新闻", "两个重点", "替换标题", "这次发生了什么")):
            errors.append(f"{key}: sceneTitle must state a concrete news change")
        if not isinstance(headline, list) or not 1 <= len(headline) <= 2 or any(not isinstance(t, str) or not t.strip() for t in headline):
            errors.append(f"{key}: supply 1-2 concrete headline lines")
        elif any(_font(layout["headlineFontSize"], True).getlength(t) + len(t) * 0.5 > layout["storyWidth"] for t in headline):
            errors.append(f"{key}: headline exceeds its measured landscape width; shorten the display copy")
        blocks = cue.get("sceneBlocks")
        if not isinstance(blocks, list) or not 1 <= len(blocks) <= 2:
            errors.append(f"{key}: supply 1-2 meaningful title/body blocks")
            continue
        for block in blocks:
            if not isinstance(block, dict) or not block.get("title") or not block.get("body"):
                errors.append(f"{key}: each block needs a title and readable explanation")
                continue
            if _font(28).getlength(str(block["title"])) > layout["storyWidth"] - 52 or measured_lines(str(block["body"]), 34, layout["storyWidth"] - 52) > 2:
                errors.append(f"{key}: block copy overflows two readable lines; do not shrink the font")
    for cue in stories:
        if cue.get("visualLayout") == "evidence-wide":
            scene = next((c for c in stories if c.get("chapter") == cue.get("chapter") and c.get("sceneKey") == cue.get("sceneKey")), cue)
            if _font(36, True).getlength(str(scene.get("sceneTitle", ""))) > 1140:
                errors.append(f"{cue.get('id')}: wide-mode headline overflows the header")
    return errors


def validate_heya_record(review: dict, episode_dir: Path, *, automatic: bool = False) -> list[str]:
    errors: list[str] = []
    candidates = review.get("titleCandidates", [])
    user_title = automatic and isinstance(candidates, list) and bool(candidates) and all(isinstance(c, dict) and c.get("style") == "user-provided" for c in candidates)
    skill = review.get("heyaSkill", {})
    source_path = PROJECT_DIR / "references/heya-upstream/SKILL.md"
    brief_path = PROJECT_DIR / "references/heya-upstream/references/00-llm-brief.md"
    if user_title and (review.get("selectedBy") != "user" or not str(review.get("userInstruction", "")).strip()):
        errors.append("A user-provided title needs its actual instruction and selectedBy=user")
    if not user_title and (not isinstance(skill, dict) or not skill.get("readAt")):
        errors.append("Record the actual heyaSkill readAt, skillSha256 and briefSha256")
        return errors
    if not user_title:
        for key, path in (("skillSha256", source_path), ("briefSha256", brief_path)):
            if not path.is_file() or skill.get(key) != hashlib.sha256(path.read_bytes()).hexdigest():
                errors.append(f"heyaSkill.{key} does not match the pinned local skill")
    minimum = 1 if automatic else 3
    if not isinstance(candidates, list) or not minimum <= len(candidates) <= 5:
        return errors + ["Record 1-5 internal title ideas for automatic selection" if automatic else "Present 3-5 distinct title candidates to the user"]
    sources_path = episode_dir / "public/sources.json"
    try:
        payload = json.loads(sources_path.read_text(encoding="utf-8-sig"))
        sources = payload if isinstance(payload, list) else payload.get("sources", [])
        source_ids = {str(s.get("source_id", s.get("id", s.get("sourceId", "")))) for s in sources if isinstance(s, dict)}
    except (OSError, ValueError, AttributeError):
        source_ids = set()
    if not user_title and not any(c.get("style") == "heya-adapted" for c in candidates if isinstance(c, dict)):
        errors.append("Include at least one heya-adapted candidate")
    if len({str(c.get("text", "")).strip() for c in candidates if isinstance(c, dict)}) != len(candidates):
        errors.append("Title candidates must be distinct")
    for index, candidate in enumerate(candidates):
        if not isinstance(candidate, dict):
            errors.append(f"Title candidate {index + 1} is not an object")
            continue
        anchors = candidate.get("factAnchors")
        if not isinstance(candidate.get("containsRumor"), bool):
            errors.append(f"Title candidate {index + 1} must explicitly declare containsRumor")
        if not isinstance(anchors, list) or not anchors:
            errors.append(f"Title candidate {index + 1} must record factAnchors for its claims and strong wording")
            continue
        for anchor in anchors:
            if not isinstance(anchor, dict) or not anchor.get("claim") or not anchor.get("reason") or not anchor.get("sourceIds"):
                errors.append(f"Title candidate {index + 1}: incomplete fact anchor")
            elif not isinstance(anchor["sourceIds"], list) or any(str(s) not in source_ids for s in anchor["sourceIds"]):
                errors.append(f"Title candidate {index + 1}: unknown source ID")
        if candidate.get("containsRumor"):
            from title_policy import UNCERTAINTY
            pattern = UNCERTAINTY if automatic else re.compile(r"或将|疑似|被曝|据传|传闻|消息称")
            if not pattern.search(str(candidate.get("text", ""))):
                errors.append(f"Title candidate {index + 1}: preserve the uncertainty in the title")
    return errors
