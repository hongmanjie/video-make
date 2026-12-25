"""Check existing raw chunks against the locked script before resuming; never regenerate."""
import argparse
import json

from episode_paths import resolve_episode_dir
from episode_content import load_namespace
from review_narration import review_episode
from audio_quality import generation_record_errors, generation_record_path
from spoken_aliases import effective_spoken_alias_pairs, spoken_sentences, text_policy
from voiceover_pipeline import atomic_json


def manifest_errors(content, review, manifest, repair_plan=None):
    errors = []
    sentences = spoken_sentences(content["NARRATION_SENTENCES"], effective_spoken_alias_pairs(content, review),
                                 policy=text_policy(content), sentence_pauses=content.get("TTS_SENTENCE_PAUSES"))
    from narration_pace import keeps_raw_chunks
    if keeps_raw_chunks(content) and manifest.get('ttsTextPolicy') != text_policy(content):
        errors.append('Current TTS manifest has a different input policy; rebuild before synthesis.')
    if repair_plan and repair_plan.get("repairs"):
        if keeps_raw_chunks(content):
            return errors+['Current narration cannot reuse a per-chunk repair plan.']
        from tts_repair import repaired_manifest_errors
        errors.extend(repaired_manifest_errors(manifest, sentences, repair_plan))
        if manifest.get("voiceId") != content.get("VOICE_ID"):
            errors.append("Raw chunk manifest uses a different voice.")
        return errors
    chunks = manifest.get("chunks", [])
    indexes = [i for chunk in chunks for i in chunk.get("sentenceIndexes", [])]
    if indexes != list(range(len(sentences))):
        errors.append("Raw chunk manifest does not cover the current narration sentences in order.")
        return errors
    for chunk in chunks:
        expected = "".join(sentences[i].strip() for i in chunk["sentenceIndexes"])
        if chunk.get("text") != expected:
            errors.append(f"{chunk.get('chunkId')}: TTS input does not match the locked script and its reading rules. Rebuild the input manifest.")
    if manifest.get("voiceId") != content.get("VOICE_ID"):
        errors.append("Raw chunk manifest uses a different voice.")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    args = parser.parse_args()
    episode = resolve_episode_dir(None, args.date)
    errors, _ = review_episode(episode)
    try:
        content = load_namespace(episode / "script/content.py")
        from audio_defaults import validate_current_contract
        validate_current_contract(content, args.date)
        review = json.loads((episode / content.get("NARRATION_REVIEW_FILE", "data/narration_review.json")).read_text(encoding="utf-8"))
        manifest = json.loads((episode / "input/tts_chunks.json").read_text(encoding="utf-8"))
        from tts_repair import load_plan
        errors.extend(manifest_errors(content, review, manifest, load_plan(episode)))
        if int(content.get("AUDIO_QA_POLICY_VERSION", 1)) >= 3:
            receipt_path = generation_record_path(episode, content)
            errors.extend(generation_record_errors(episode, content))
            if receipt_path.is_file() and content.get("TTS_ENGINE") == "voxcpm2-local":
                receipt = json.loads(generation_record_path(episode, content).read_text(encoding="utf-8"))
                if receipt.get("voiceId") != content["VOICE_ID"]:
                    errors.append("Raw audio belongs to another voice. Run voiceover:generate for the full episode.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(str(exc))
    report = {"status": "failed" if errors else "passed", "errors": errors,
              "scope": "Locked script and existing raw chunk integrity; not a listening or release review."}
    atomic_json(episode / "qa/audio-preflight.json", report)
    print(json.dumps(report, ensure_ascii=False))
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
