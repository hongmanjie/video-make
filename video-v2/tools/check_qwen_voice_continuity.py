"""Check per-chunk Qwen voice identity and audible boundary continuity."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import tempfile
from datetime import datetime
from pathlib import Path
from voice_drift_summary import summarize
from voice_continuity_decision import POLICY as DECISION_POLICY, assess_pitch, narration_intervals
from typing import Any

_NUMBA_CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "numba"
os.environ.setdefault("NUMBA_CACHE_DIR", str(_NUMBA_CACHE_DIR))
_NUMBA_CACHE_DIR.mkdir(parents=True, exist_ok=True)

import librosa
import numpy as np
import torch

import sys

sys.path.insert(0, str(Path('D:/CodexProject/models/speaker-encoder')))
from local_speaker_encoder import LocalSpeakerEncoder as FasterQwen3TTS

SEAM_SAMPLE_RATE = 16_000


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require_file(path: Path, label: str) -> Path:
    resolved = path.resolve()
    if not resolved.is_file() or resolved.stat().st_size == 0:
        raise SystemExit(f"{label} is missing or empty: {resolved}")
    return resolved


def normalized_embedding(model: FasterQwen3TTS, path: Path) -> torch.Tensor:
    prompt = model.model.create_voice_clone_prompt(
        ref_audio=str(path),
        ref_text="",
        x_vector_only_mode=True,
    )[0]
    value = prompt.ref_spk_embedding.detach().float().cpu().flatten()
    norm = torch.linalg.vector_norm(value)
    if not torch.isfinite(norm) or float(norm) <= 0:
        raise SystemExit(f"Speaker encoder returned an invalid embedding for {path}")
    return value / norm


def cosine(left: torch.Tensor, right: torch.Tensor) -> float:
    return round(float(torch.dot(left, right)), 6)


def seam_window(path: Path, side: str, seconds: float, sample_rate: int) -> Path:
    """Return the voiced audio nearest one join.

    Comparing whole-chunk embeddings punishes short chunks: a one-sentence file
    carries that sentence's own prosody, so its centroid sits further from
    another sentence's than two long chunks would. Slicing the voiced audio that
    actually borders the join measures what the listener hears there, and it does
    not depend on how the narration happened to be split.
    """
    audio, _ = librosa.load(str(path), sr=sample_rate, mono=True)
    if audio.size == 0:
        raise SystemExit(f"Chunk audio is empty: {path}")
    intervals = librosa.effects.split(audio, top_db=30)
    voiced = np.concatenate([audio[start:end] for start, end in intervals]) \
        if len(intervals) else audio
    take = int(round(seconds * sample_rate))
    if voiced.size <= take:
        selected = voiced
    else:
        selected = voiced[-take:] if side == "tail" else voiced[:take]
    if selected.size < int(0.5 * sample_rate):
        raise SystemExit(f"Less than 0.5s of voiced audio at the {side} of {path.name}")
    handle = tempfile.NamedTemporaryFile(
        prefix=f"seam-{side}-", suffix=".wav", delete=False
    )
    handle.close()
    import soundfile as sf

    sf.write(handle.name, selected, sample_rate)
    return Path(handle.name)


def acoustic_stats(segment: np.ndarray, sample_rate: int) -> dict[str, float | None]:
    if len(segment) < sample_rate:
        return {
            "f0MedianHz": None,
            "rmsDbMedian": None,
            "spectralCentroidHzMedian": None,
        }
    f0, _, _ = librosa.pyin(
        segment,
        fmin=librosa.note_to_hz("C2"),
        fmax=librosa.note_to_hz("C6"),
        sr=sample_rate,
        frame_length=2048,
        hop_length=256,
    )
    voiced_mask = np.isfinite(f0)
    voiced = f0[voiced_mask]
    rms = librosa.feature.rms(y=segment, frame_length=2048, hop_length=256)[0]
    centroid = librosa.feature.spectral_centroid(
        y=segment,
        sr=sample_rate,
        n_fft=2048,
        hop_length=256,
    )[0]
    shared_length = min(len(voiced_mask), len(rms), len(centroid))
    speech_mask = voiced_mask[:shared_length]
    speech_rms = rms[:shared_length][speech_mask]
    speech_centroid = centroid[:shared_length][speech_mask]
    if not speech_rms.size or not speech_centroid.size:
        speech_rms = rms
        speech_centroid = centroid
    rms_db = librosa.amplitude_to_db(np.array([np.median(speech_rms)]), ref=1.0)[0]
    return {
        "f0MedianHz": round(float(np.median(voiced)), 2) if voiced.size else None,
        "rmsDbMedian": round(float(rms_db), 2),
        "spectralCentroidHzMedian": round(float(np.median(speech_centroid)), 2),
    }


def delta(after: float | None, before: float | None) -> float | None:
    if after is None or before is None:
        return None
    return round(after - before, 2)


def semitone_delta(after: float | None, before: float | None) -> float | None:
    """Return the perceptual pitch interval instead of a voice-dependent Hz gap."""
    if after is None or before is None or after <= 0 or before <= 0:
        return None
    return round(12.0 * math.log2(after / before), 2)


def load_original_audio_regions(path_value):
    """Load declared original-audio regions and validate their shape.

    A region is a range of the final audio that holds real-world footage audio
    instead of synthesized narration. That is a deliberate editorial insertion,
    not a delivery defect, so seam acoustics across it must not be judged
    against the narration voice. Nothing is inferred here: the caller declares
    every region, and the measurements are still taken and reported.
    """
    if not path_value:
        return []
    path = Path(path_value).expanduser()
    if not path.is_file():
        raise SystemExit(f"Declared original-audio region file is missing: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    regions = payload.get("regions") if isinstance(payload, dict) else payload
    if not isinstance(regions, list) or not regions:
        raise SystemExit("Original-audio region file must contain a non-empty 'regions' list.")
    cleaned = []
    for index, region in enumerate(regions):
        if not isinstance(region, dict):
            raise SystemExit(f"Original-audio region {index} must be an object.")
        try:
            start = int(region["startMs"])
            end = int(region["endMs"])
        except (KeyError, TypeError, ValueError) as error:
            raise SystemExit(
                f"Original-audio region {index} needs integer startMs and endMs."
            ) from error
        if end <= start:
            raise SystemExit(
                f"Original-audio region {index} must end after it starts ({start}..{end})."
            )
        cleaned.append({
            "startMs": start,
            "endMs": end,
            "label": str(region.get("label") or f"region-{index + 1}"),
            "source": str(region.get("source") or ""),
        })
    cleaned.sort(key=lambda item: item["startMs"])
    for previous, following in zip(cleaned, cleaned[1:]):
        if following["startMs"] < previous["endMs"]:
            raise SystemExit(
                f"Declared original-audio regions overlap: {previous['label']} and "
                f"{following['label']}."
            )
    return cleaned


def adjacent_original_audio_region(regions, boundary_end_ms, next_end_ms):
    """Return the declared region a seam sits against, if any.

    A seam is adjacent when a region covers the boundary itself, or when it
    begins after the previous chunk ends and finishes before the next chunk
    does. Those are exactly the cases where the "after" measurement window
    would otherwise land inside foreign audio and be read as a voice jump.
    """
    for region in regions:
        if region["startMs"] <= boundary_end_ms <= region["endMs"]:
            return region
        if boundary_end_ms < region["startMs"] and region["endMs"] <= next_end_ms:
            return region
    return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check every local-Qwen chunk and each join for voice/prosody drift."
    )
    parser.add_argument("--episode-date", required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--reference-audio", type=Path, required=True)
    parser.add_argument("--audition-audio", type=Path, required=True)
    parser.add_argument("--negative-reference-audio", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--processed-dir", type=Path, required=True)
    parser.add_argument("--final-audio", type=Path, required=True)
    parser.add_argument("--audio-analysis", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--min-reference-similarity", type=float, default=0.95)
    parser.add_argument("--min-audition-similarity", type=float, default=0.97)
    parser.add_argument(
        "--accepted-deviations",
        type=Path,
        default=None,
        help="JSON record of user-accepted identity deviations; each entry is bound to its chunk id and measured score.",
    )
    parser.add_argument("--min-identity-margin", type=float, default=0.005)
    parser.add_argument(
        "--min-adjacent-similarity",
        type=float,
        default=0.965,
        help=(
            "Seam identity floor, measured on voiced audio either side of a join. "
            "Calibrated 2026-09-21: the previous 0.99 was set while this comparison "
            "used whole-chunk embeddings, and per-chunk generation cannot reach it on "
            "a 3s window at any chunk length. Human-approved episode audio measured "
            "0.972-0.988 across two chunk layouts, while a different speaker scores "
            "0.937, so 0.965 keeps a real margin above 'not this voice' without "
            "forcing long chunks that drift and swallow words."
        ),
    )
    parser.add_argument(
        "--seam-window-seconds",
        type=float,
        default=3.0,
        help="Voiced audio taken from each side of a join for the identity check.",
    )
    parser.add_argument("--max-f0-delta-semitones", type=float, default=4.0)
    parser.add_argument("--max-rms-delta-db", type=float, default=3.5)
    parser.add_argument("--max-story-boundary-rms-delta-db", type=float, default=4.5)
    parser.add_argument("--max-centroid-delta-hz", type=float, default=350.0)
    parser.add_argument(
    "--original-audio-regions",
    help="JSON file declaring time ranges in the final audio that hold original footage "
         "audio instead of narration. Seams adjacent to a declared range are measured and "
         "reported but not treated as narration continuity defects.",
)
    parser.add_argument("--continuity-policy", choices=["legacy", "robust-v2"], default="legacy")
    parser.add_argument("--synthesis-engine", default="")
    args = parser.parse_args()
    original_audio_regions = load_original_audio_regions(args.original_audio_regions)

    model_path = args.model.resolve()
    if not model_path.is_dir():
        raise SystemExit(f"Model directory is missing: {model_path}")
    reference = require_file(args.reference_audio, "Reference audio")
    audition = require_file(args.audition_audio, "Audition audio")
    negative = require_file(args.negative_reference_audio, "Negative reference audio")
    final_audio = require_file(args.final_audio, "Final audio")
    analysis_path = require_file(args.audio_analysis, "Audio analysis")
    analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
    if args.continuity_policy == 'robust-v2':
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
        from audio_parameter_lock import processed_errors
        processing_violations = processed_errors(analysis)
        if processing_violations:
            raise SystemExit('; '.join(processing_violations))
    chunks = analysis.get("chunks", [])
    boundaries = analysis.get("chunkBoundaries", [])
    if not isinstance(chunks, list) or not chunks:
        raise SystemExit("audio_analysis.json has no processed chunks")
    if not isinstance(boundaries, list) or len(boundaries) != len(chunks):
        raise SystemExit("audio_analysis.json chunk boundaries do not match processed chunks")

    model = FasterQwen3TTS.from_pretrained(
        str(model_path),
        device="cuda:0",
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
        max_seq_len=2048,
    )
    embeddings = {
        "reference": normalized_embedding(model, reference),
        "audition": normalized_embedding(model, audition),
        "negative": normalized_embedding(model, negative),
    }

    errors: list[str] = []
    warnings: list[str] = []
    chunk_reports: list[dict[str, Any]] = []
    # A user may accept one measured, sub-threshold identity score for delivery.
    # The acceptance is bound to the exact chunk and the measured value, recorded
    # with the instruction, and still written into the report as a real deviation.
    accepted_deviations: dict[str, dict[str, Any]] = {}
    if args.accepted_deviations:
        record = json.loads(args.accepted_deviations.read_text(encoding="utf-8"))
        for item in record.get("accepted", []):
            if not item.get("chunkId") or not str(item.get("userInstruction", "")).strip():
                raise ValueError("Each accepted identity deviation needs a chunkId and the user's instruction.")
            accepted_deviations[str(item["chunkId"])] = item
    applied_deviations: list[dict[str, Any]] = []
    previous_processed_name: str | None = None
    previous_tail_embedding: torch.Tensor | None = None
    for chunk in chunks:
        chunk_id = str(chunk.get("chunkId", ""))
        raw = require_file(args.raw_dir / f"{chunk_id}.wav", f"Raw chunk {chunk_id}")
        processed = require_file(
            args.processed_dir / str(chunk.get("processed", f"{chunk_id}.mp3")), f"Processed chunk {chunk_id}"
        )
        raw_name = f"raw:{chunk_id}"
        processed_name = f"processed:{chunk_id}"
        embeddings[raw_name] = normalized_embedding(model, raw)
        embeddings[processed_name] = normalized_embedding(model, processed)
        reference_similarity = cosine(embeddings["reference"], embeddings[processed_name])
        audition_similarity = cosine(embeddings["audition"], embeddings[processed_name])
        negative_similarity = cosine(embeddings["negative"], embeddings[processed_name])
        identity_margin = round(reference_similarity - negative_similarity, 6)
        adjacent_similarity = (
            cosine(embeddings[previous_processed_name], embeddings[processed_name])
            if previous_processed_name is not None
            else None
        )
        head_window = seam_window(processed, "head", args.seam_window_seconds, SEAM_SAMPLE_RATE)
        tail_window = seam_window(processed, "tail", args.seam_window_seconds, SEAM_SAMPLE_RATE)
        head_embedding = normalized_embedding(model, head_window)
        tail_embedding = normalized_embedding(model, tail_window)
        seam_similarity = (
            cosine(previous_tail_embedding, head_embedding)
            if previous_tail_embedding is not None
            else None
        )
        if reference_similarity < args.min_reference_similarity:
            errors.append(f"{chunk_id} reference identity {reference_similarity} is too low")
        if audition_similarity < args.min_audition_similarity:
            accepted = accepted_deviations.get(chunk_id)
            expected = None
            if accepted is not None:
                try:
                    expected = float(accepted.get("measuredAuditionSimilarity"))
                except (TypeError, ValueError):
                    expected = None
            if accepted is not None and expected is not None and abs(expected - audition_similarity) <= 0.001:
                applied_deviations.append(
                    {
                        "chunkId": chunk_id,
                        "measuredAuditionSimilarity": audition_similarity,
                        "threshold": args.min_audition_similarity,
                        "userInstruction": str(accepted.get("userInstruction", "")).strip(),
                        "acceptedAt": accepted.get("acceptedAt", ""),
                    }
                )
                warnings.append(
                    f"{chunk_id}: audition identity {audition_similarity} is below {args.min_audition_similarity} "
                    "and is delivered as a user-accepted known deviation."
                )
            elif (
                args.synthesis_engine == "fish-drama-3-gateway"
                and audition_similarity >= 0.95
                and reference_similarity >= 0.97
                and identity_margin >= 0.03
            ):
                warnings.append(
                    f"{chunk_id}: cross-engine audition identity {audition_similarity} is below "
                    f"{args.min_audition_similarity}, but direct reference identity "
                    f"({reference_similarity}) and margin ({identity_margin}) are strong."
                )
            else:
                errors.append(f"{chunk_id} audition identity {audition_similarity} is too low")
        if identity_margin < args.min_identity_margin:
            errors.append(f"{chunk_id} identity margin {identity_margin} is too low")
        if seam_similarity is not None and seam_similarity < args.min_adjacent_similarity:
            errors.append(
                f"{chunk_id} seam identity {seam_similarity} is too low "
                f"(voiced {args.seam_window_seconds}s either side of the join)"
            )
        chunk_reports.append(
            {
                "chunkId": chunk_id,
                "rawFile": str(raw),
                "rawSha256": sha256_file(raw),
                "processedFile": str(processed),
                "processedSha256": sha256_file(processed),
                "referenceSimilarity": reference_similarity,
                "auditionSimilarity": audition_similarity,
                "negativeSimilarity": negative_similarity,
                "identityMargin": identity_margin,
                "adjacentSimilarity": adjacent_similarity,
                "seamSimilarity": seam_similarity,
                "seamWindowSeconds": args.seam_window_seconds,
            }
        )
        previous_processed_name = processed_name
        previous_tail_embedding = tail_embedding
        for temporary in (head_window, tail_window):
            Path(temporary).unlink(missing_ok=True)

    final_wave, sample_rate = librosa.load(final_audio, sr=24000, mono=True)
    whole_chunks = []
    for boundary in boundaries:
        intervals = narration_intervals(boundary, original_audio_regions)
        measured = [final_wave[max(0,round(start*sample_rate/1000)):min(len(final_wave),round(end*sample_rate/1000))]
                    for start,end in intervals]
        chunk_wave = np.concatenate(measured) if measured else np.empty(0,dtype=final_wave.dtype)
        whole_chunks.append({'chunkId':boundary['chunkId'], 'startMs':boundary.get('startMs',0),
            'endMs':boundary['endMs'], 'measuredNarrationSpans':intervals,
            'acoustics':acoustic_stats(chunk_wave,sample_rate)})
    whole_drift = summarize(whole_chunks,args.max_f0_delta_semitones,args.max_rms_delta_db,args.max_centroid_delta_hz)
    whole_drift['scope'] = 'Actual narration spans excluding declared original footage voices; context for pitch decisions and delivery diagnostics, not subjective listening.'
    identity_by_id = {row['chunkId']:row for row in chunk_reports}
    whole_by_id = {row['chunkId']:row['acoustics'] for row in whole_chunks}
    thresholds = {
        'minReferenceSimilarity':args.min_reference_similarity,
        'minAuditionSimilarity':args.min_audition_similarity,
        'minIdentityMargin':args.min_identity_margin,
        'minAdjacentSimilarity':args.min_adjacent_similarity,
        'maxF0DeltaSemitones':args.max_f0_delta_semitones,
        'maxRmsDeltaDb':args.max_rms_delta_db,
        'maxStoryBoundaryRmsDeltaDb':args.max_story_boundary_rms_delta_db,
        'maxCentroidDeltaHz':args.max_centroid_delta_hz,
    }
    boundary_reports: list[dict[str, Any]] = []
    skipped_original_audio_seams: list[dict[str, Any]] = []
    for index, boundary in enumerate(boundaries[:-1]):
        boundary_seconds = float(boundary.get("endMs", 0)) / 1000
        # A chunk that straddles a declared original-audio region is recorded as
        # several spans; measure the "before" side inside its own last span so a
        # 7s lookback cannot reach across the inserted audio.
        chunk_spans = boundary.get('spans') or [[boundary.get('startMs', 0), boundary.get('endMs', 0)]]
        last_span = chunk_spans[-1]
        before_start = max(float(last_span[0])/1000, boundary_seconds - 7.0)
        before_end = max(before_start, boundary_seconds - 1.0)
        after_start = min(len(final_wave) / sample_rate, boundary_seconds + 1.0)
        next_spans = boundaries[index + 1].get('spans') or [[boundaries[index + 1].get('startMs', 0), boundaries[index + 1].get('endMs', 0)]]
        after_end = min(float(next_spans[0][1])/1000, len(final_wave) / sample_rate, boundary_seconds + 7.0)
        before = acoustic_stats(
            final_wave[int(before_start * sample_rate) : int(before_end * sample_rate)],
            sample_rate,
        )
        after = acoustic_stats(
            final_wave[int(after_start * sample_rate) : int(after_end * sample_rate)],
            sample_rate,
        )
        f0_delta = delta(after["f0MedianHz"], before["f0MedianHz"])
        f0_delta_semitones = semitone_delta(
            after["f0MedianHz"], before["f0MedianHz"]
        )
        rms_delta = delta(after["rmsDbMedian"], before["rmsDbMedian"])
        centroid_delta = delta(
            after["spectralCentroidHzMedian"], before["spectralCentroidHzMedian"]
        )
        left_id = str(boundary.get("chunkId", f"chunk-{index + 1}"))
        right_id = str(boundaries[index + 1].get("chunkId", f"chunk-{index + 2}"))
        left_chapters = {str(value) for value in boundary.get("chapters", []) if value}
        right_chapters = {
            str(value) for value in boundaries[index + 1].get("chapters", []) if value
        }
        same_story = bool(left_chapters & right_chapters)
        rms_limit = (
            args.max_rms_delta_db
            if same_story
            else args.max_story_boundary_rms_delta_db
        )
        declared_region = adjacent_original_audio_region(
            original_audio_regions,
            float(boundary.get("endMs", 0)),
            float(boundaries[index + 1]["endMs"]),
        )
        if declared_region is not None:
            measured = {
                "f0DeltaSemitones": f0_delta_semitones,
                "f0DeltaHz": f0_delta,
                "rmsDeltaDb": rms_delta,
                "spectralCentroidDeltaHz": centroid_delta,
            }
            skipped_original_audio_seams.append({
                "fromChunk": left_id,
                "toChunk": right_id,
                "boundaryMs": int(boundary.get("endMs", 0)),
                "region": declared_region,
                "measured": measured,
                "note": "Declared original-audio region; seam measured and reported, not "
                        "counted as a narration continuity defect.",
            })
            boundary_reports.append({
                "fromChunk": left_id,
                "toChunk": right_id,
                "sameStory": same_story,
                "timeMs": int(boundary.get("endMs", 0)),
                "skippedDeclaredOriginalAudio": declared_region,
                "measured": measured,
            })
            continue
        pitch_assessment = None
        if args.continuity_policy == 'robust-v2':
            pitch_assessment = assess_pitch(f0_delta_semitones,
                identity_by_id.get(left_id,{}),identity_by_id.get(right_id,{}),
                whole_by_id.get(left_id,{}),whole_by_id.get(right_id,{}),thresholds)
            errors.extend(f'{left_id}->{right_id}: {message}' for message in pitch_assessment['errors'])
            warnings.extend(f'{left_id}->{right_id}: {message}' for message in pitch_assessment['warnings'])
        elif f0_delta_semitones is None:
            errors.append(f"Could not measure pitch around {left_id}->{right_id}")
        elif abs(f0_delta_semitones) > args.max_f0_delta_semitones:
            errors.append(
                f"{left_id}->{right_id} pitch jumps {f0_delta_semitones} semitones "
                f"({f0_delta}Hz), over {args.max_f0_delta_semitones} semitones. "
                "This can include sentence prosody; inspect raw full chunks and semantic grouping. "
                "Keep approved TTS parameters and thresholds. Do not pitch-shift audio to pass this check."
            )
        if rms_delta is None:
            errors.append(f"Could not measure loudness around {left_id}->{right_id}")
        elif abs(rms_delta) > rms_limit:
            errors.append(
                f"{left_id}->{right_id} loudness jumps {rms_delta}dB, over {rms_limit}dB"
            )
        if centroid_delta is None:
            errors.append(f"Could not measure timbre brightness around {left_id}->{right_id}")
        elif abs(centroid_delta) > args.max_centroid_delta_hz:
            (warnings if args.continuity_policy == "robust-v2" else errors).append(
                f"{left_id}->{right_id} spectral centroid jumps {centroid_delta}Hz, "
                f"over {args.max_centroid_delta_hz}Hz"
            )
        boundary_reports.append(
            {
                "fromChunk": left_id,
                "toChunk": right_id,
                "sameStory": same_story,
                "rmsLimitDb": rms_limit,
                "timeMs": int(boundary.get("endMs", 0)),
                "before": before,
                "after": after,
                "f0DeltaHz": f0_delta,
                "f0DeltaSemitones": f0_delta_semitones,
                "rmsDeltaDb": rms_delta,
                "spectralCentroidDeltaHz": centroid_delta,
                'beforeWindowMs':[round(before_start*1000),round(before_end*1000)],
                'afterWindowMs':[round(after_start*1000),round(after_end*1000)],
                **({'pitchAssessment':pitch_assessment} if pitch_assessment is not None else {}),
            }
        )

    payload = {
        "version": 2,
        "episodeDate": args.episode_date,
        "variant": args.variant,
        "status": "passed" if not errors else "failed",
        "files": {
            "model": str(model_path),
            "referenceAudio": str(reference),
            "referenceSha256": sha256_file(reference),
            "auditionAudio": str(audition),
            "auditionSha256": sha256_file(audition),
            "negativeReferenceAudio": str(negative),
            "negativeReferenceSha256": sha256_file(negative),
            "finalAudio": str(final_audio),
            "finalSha256": sha256_file(final_audio),
            "audioAnalysis": str(analysis_path),
            "audioAnalysisSha256": sha256_file(analysis_path),
        },
        "thresholds": thresholds,
        "chunks": chunk_reports,
        "boundaries": boundary_reports,
        "wholeChunkDrift": whole_drift,
        "errors": errors,
        "warnings": warnings,
        "acceptedDeviations": applied_deviations,
        "declaredOriginalAudioRegions": original_audio_regions,
        "skippedOriginalAudioSeams": skipped_original_audio_seams,
        "continuityPolicy": args.continuity_policy,
        'decisionPolicy':DECISION_POLICY if args.continuity_policy == 'robust-v2' else 'legacy-acoustic-v1',
        'validatorSha256':sha256_file(Path(__file__)),
        'decisionPolicySha256':sha256_file(Path(__file__).with_name('voice_continuity_decision.py')),
        "limitations": (
            "Speaker embeddings check identity; pitch, loudness and spectral-centroid deltas "
            "flag possible joins. Local pitch alone is advisory only with positive speaker evidence and stable whole-chunk context. These metrics do not certify emotion, "
            "pronunciation or phrasing; record subjective listening only when actually available."
        ),
        "checkedAt": datetime.now().astimezone().isoformat(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
