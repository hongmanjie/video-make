"""Persistent, local TTS-only repairs. Never edit the approved narration or seed."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import re

PLAN = "input/tts_repair_plan.json"
QUOTES = '“”„‟«»「」『』"'


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def word_stream(text: str) -> str:
    # Preserve Latin case, numbers and all Han characters. No phonetic aliases.
    return "".join(c for c in text if c.isalnum())


def punctuation_only(original: str, replacement: str) -> None:
    if not replacement.strip() or word_stream(original) != word_stream(replacement):
        raise ValueError("TTS repair may change punctuation/spacing only; preserve every word, number and English term.")
    # Version dots, decimal points, signs and within-word apostrophes are content.
    tokens = lambda s: re.findall(r"[A-Za-z0-9]+(?:[._+'’/-][A-Za-z0-9]+)*", s)
    if tokens(original) != tokens(replacement):
        raise ValueError("TTS repair changed a Latin/version/number token.")
    symbols = lambda s: "".join(c for c in s if c in "%％$¥￥€£+-=×÷<>≤≥")
    if symbols(original) != symbols(replacement):
        raise ValueError("TTS repair changed a percentage, currency or mathematical sign.")


def load_plan(episode: Path) -> dict:
    path = episode / PLAN
    if not path.is_file():
        return {"version": 1, "repairs": []}
    value = json.loads(path.read_text(encoding="utf-8"))
    if value.get("version") != 1 or not isinstance(value.get("repairs"), list):
        raise ValueError("Invalid input/tts_repair_plan.json; restore the last recorded plan.")
    return value


def apply_repairs(chunks: list[dict], plan: dict, sentences: list[str]) -> list[dict]:
    result = copy.deepcopy(chunks)
    seen = set()
    for repair in plan.get("repairs", []):
        cid = repair["chunkId"]
        if cid in seen:
            raise ValueError("Duplicate TTS repair: " + cid)
        seen.add(cid)
        positions = [i for i, c in enumerate(result) if c["chunkId"] == cid]
        if len(positions) != 1:
            raise ValueError(f"{cid}: base pack changed; re-plan this repair from the current manifest.")
        pos = positions[0]
        chunk = result[pos]
        indexes = chunk["sentenceIndexes"]
        if indexes != repair["sentenceIndexes"] or digest(chunk["text"]) != repair["sourceTextSha256"]:
            raise ValueError(f"{cid}: repair binding is stale; preserve successful chunks and re-plan the changed chunk.")
        groups = repair.get("groups") or [{"sentenceIndexes": indexes, "text": chunk["text"]}]
        if [j for g in groups for j in g["sentenceIndexes"]] != indexes:
            raise ValueError(f"{cid}: repair must cover the same whole sentences once, in order.")
        replacements = []
        for number, group in enumerate(groups):
            ids = group["sentenceIndexes"]
            if not ids:
                raise ValueError("Empty TTS repair group.")
            source = "".join(sentences[j].strip() for j in ids)
            text = str(group["text"])
            punctuation_only(source, text)
            item = copy.deepcopy(chunk)
            item.update(chunkId=cid if len(groups) == 1 else cid + "-" + chr(97 + number),
                        sentenceIndexes=ids, text=text, charCount=len(text),
                        repairParentId=cid, repairReason=repair["reason"],
                        repairSourceTextSha256=repair["sourceTextSha256"])
            if "displayText" in item:
                # Display content is still the approved text, not TTS punctuation.
                item["displayText"] = "".join(repair["displaySentences"][str(j)] for j in ids)
                if "ttsTextNormalized" in item:
                    item["ttsTextNormalized"] = text != item["displayText"]
            if "firstSentenceIndex" in item:
                item.update(firstSentenceIndex=ids[0], lastSentenceIndex=ids[-1])
            replacements.append(item)
        result[pos:pos + 1] = replacements
    return result


def repaired_manifest_errors(manifest: dict, sentences: list[str], plan: dict) -> list[str]:
    """Validate both repaired and unchanged inputs, including exact repair text."""
    actual = manifest.get("chunks", [])
    indexes = [i for c in actual for i in c.get("sentenceIndexes", [])]
    if indexes != list(range(len(sentences))):
        return ["TTS manifest must cover each current sentence once, in order."]
    base = []
    parents = {r["chunkId"]: r for r in plan.get("repairs", [])}
    restored = set()
    for chunk in actual:
        cid = chunk.get("repairParentId", chunk["chunkId"])
        if cid in parents:
            if cid not in restored:
                base.append(parents[cid]["baseChunk"])
                restored.add(cid)
        else:
            expected = "".join(sentences[j].strip() for j in chunk["sentenceIndexes"])
            if chunk.get("text") != expected:
                return [chunk["chunkId"] + ": input differs from the current original words/TTS policy."]
            base.append(chunk)
    try:
        expected = apply_repairs(base, plan, sentences)
    except (ValueError, KeyError, TypeError) as exc:
        return [str(exc)]
    if [(c["chunkId"], c["sentenceIndexes"], c["text"]) for c in actual] != [(c["chunkId"], c["sentenceIndexes"], c["text"]) for c in expected]:
        return ["TTS manifest differs from the persistent repair plan; run prepare_tts_chunks.py again."]
    return []
