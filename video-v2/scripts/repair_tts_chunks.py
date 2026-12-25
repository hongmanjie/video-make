"""Inspect/apply a diagnosed failure without changing the approved copy or good WAVs."""
from __future__ import annotations
import argparse
import copy
from datetime import datetime
import json
from pathlib import Path
import shutil

from episode_paths import resolve_episode_dir
from tts_repair import PLAN, QUOTES, apply_repairs, digest, load_plan, punctuation_only


def main():
    p = argparse.ArgumentParser(description=__doc__)
    where = p.add_mutually_exclusive_group(required=True)
    where.add_argument("--date")
    where.add_argument("--episode-dir", help="Explicit episode/isolated recovery fixture directory.")
    p.add_argument("--chunk-id", required=True, help="Base failed chunk ID, even after a prior repair.")
    p.add_argument("--action", choices=("inspect", "quotes", "punctuation", "split"), default="inspect")
    p.add_argument("--text-file", type=Path, help="UTF-8 TTS-only punctuation replacement; never a phonetic translation.")
    p.add_argument("--split-before", type=int, nargs="+", help="Actual whole sentence indexes at semantic boundaries.")
    p.add_argument("--group", type=int, help="1-based failed group inside an existing split repair; preserves good child WAVs.")
    p.add_argument("--reason", default="", help="Observed failure and why this changed input is appropriate.")
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    episode = resolve_episode_dir(args.episode_dir, args.date)
    path = episode / "input/tts_chunks.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    plan = load_plan(episode)
    old = next((r for r in plan["repairs"] if r["chunkId"] == args.chunk_id), None)
    chunk = copy.deepcopy(old["baseChunk"] if old else next(c for c in manifest["chunks"] if c["chunkId"] == args.chunk_id))
    import runpy
    content = runpy.run_path(str(episode / "script/content.py"))
    from narration_pace import keeps_raw_chunks
    if keeps_raw_chunks(content) and (args.action != 'inspect' or args.apply):
        p.error('Current episodes use the submitted wording as a complete take. Diagnose the input without patching the existing audio.')
    display = list(content["NARRATION_SENTENCES"])
    if "TOPIC" in content:
        from spoken_aliases import spoken_sentences, effective_spoken_alias_pairs, text_policy
        review_path = episode / content.get("NARRATION_REVIEW_FILE", "data/narration_review.json")
        review = json.loads(review_path.read_text(encoding="utf-8"))
        spoken = spoken_sentences(display, effective_spoken_alias_pairs(content, review), policy=text_policy(content))
    else:
        spoken = display
    if args.action == "inspect":
        report = {"chunkId": args.chunk_id, "chars": len(chunk["text"]), "sentenceIndexes": chunk["sentenceIndexes"],
                  "hasQuotes": any(c in QUOTES for c in chunk["text"]), "priorRepair": old,
                  "next": "Diagnose actual missing tail first. Try quotes/punctuation only near the observed failure; then split whole sentences. Fixed seed and voice remain unchanged. Duration/rate alone cannot prove completeness."}
        print(json.dumps(report, ensure_ascii=False, indent=2)); return
    if not args.reason.strip():
        p.error("--reason must describe the actual diagnosed failure; do not repair all episodes preemptively.")
    repair = copy.deepcopy(old) if old else {"chunkId": args.chunk_id, "baseChunk": chunk,
                "sourceTextSha256": digest(chunk["text"]), "sentenceIndexes": chunk["sentenceIndexes"],
                "displaySentences": {str(i): display[i] for i in chunk["sentenceIndexes"]}, "history": []}
    if len(repair["history"]) >= 3:
        p.error("Three changed-input plans already recorded. Diagnose the exact remaining failure instead of blind retries.")
    ids = chunk["sentenceIndexes"]
    if args.action == "split":
        if len(ids) < 2 or not args.split_before:
            p.error("Use --split-before with a real whole-sentence boundary. For one sentence use a punctuation-only clause break.")
        breaks = sorted(set(args.split_before))
        if any(i not in ids[1:] for i in breaks):
            p.error("Split boundaries must be inside this failed chunk.")
        spans, group = [], []
        for i in ids:
            if i in breaks:
                spans.append(group); group = []
            group.append(i)
        spans.append(group)
        # Prior quote removal is retained when it was the first diagnosis.
        unquote = any(h["action"] == "quotes" for h in repair["history"])
        repair["groups"] = [{"sentenceIndexes": g, "text": "".join(spoken[i].strip() for i in g)} for g in spans]
        if unquote:
            for g in repair["groups"]:
                g["text"] = g["text"].translate(str.maketrans({q: " " for q in QUOTES}))
    else:
        groups = copy.deepcopy(repair.get("groups", [{"sentenceIndexes": ids, "text": chunk["text"]}]))
        if len(groups) > 1 and args.group is None:
            p.error("Use --group for the failed child only; preserve the other split groups.")
        number = (args.group or 1) - 1
        if number < 0 or number >= len(groups):
            p.error("--group is outside the current repair groups.")
        current = groups[number]["text"]
        if args.action == "quotes":
            replacement = current.translate(str.maketrans({q: " " for q in QUOTES}))
        else:
            if args.text_file is None:
                p.error("punctuation requires --text-file")
            replacement = args.text_file.read_text(encoding="utf-8-sig").strip()
        punctuation_only(current, replacement)
        groups[number]["text"] = replacement
        repair["groups"] = groups
    before = [(g["sentenceIndexes"], g["text"]) for g in (old or {}).get("groups", [{"sentenceIndexes": ids, "text": chunk["text"]}])]
    after = [(g["sentenceIndexes"], g["text"]) for g in repair["groups"]]
    if before == after:
        p.error("This produces the same input; identical retries are not a repair.")
    repair["reason"] = args.reason.strip()
    repair["history"].append({"action": args.action, "reason": args.reason.strip(), "at": datetime.now().astimezone().isoformat()})
    plan["repairs"] = [r for r in plan["repairs"] if r["chunkId"] != args.chunk_id] + [repair]
    parents = {r["chunkId"]: r for r in plan["repairs"]}
    base, seen = [], set()
    for item in manifest["chunks"]:
        parent = item.get("repairParentId", item["chunkId"])
        if parent in parents:
            if parent not in seen:
                base.append(parents[parent]["baseChunk"]); seen.add(parent)
        else:
            base.append(item)
    updated = apply_repairs(base, plan, spoken)
    previous_inputs = {c["chunkId"]: c["text"] for c in manifest["chunks"]}
    next_inputs = {c["chunkId"]: c["text"] for c in updated}
    changed = [c["chunkId"] for c in updated if previous_inputs.get(c["chunkId"]) != c["text"]]
    if args.apply:
        audit = episode / "input/tts-repairs" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        audit.mkdir(parents=True)
        shutil.copy2(path, audit / "tts_chunks.before.json")
        if (episode / PLAN).exists():
            shutil.copy2(episode / PLAN, audit / "tts_repair_plan.before.json")
        # Only superseded failed audio leaves the glob consumed by downstream.
        old_ids = {cid for cid, text in previous_inputs.items() if next_inputs.get(cid) != text}
        for cid in old_ids:
            wav = episode / "input/raw_voice_chunks" / (cid + ".wav")
            if wav.exists():
                shutil.move(str(wav), str(audit / wav.name))
        manifest["chunks"] = updated
        for target, value in ((episode / PLAN, plan), (path, manifest)):
            temp = target.with_suffix(target.suffix + ".tmp")
            temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            temp.replace(target)
    print(json.dumps({"applied": args.apply, "regenerateOnly": changed,
            "seedChanged": False, "scriptChanged": False, "plan": PLAN,
            "followup": "Generate these IDs only, then resume normal completeness, identity, continuity and real alignment checks."}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
