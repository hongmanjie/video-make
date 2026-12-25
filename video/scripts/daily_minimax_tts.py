"""Daily MiniMax Audio handoff, lossless-source import and engine-specific QA.

This module never logs in, synthesizes speech, calls a private endpoint, or spends
credits. Browser/manual/API producers feed the same approved-text import route.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from episode_paths import PROJECT_DIR, resolve_episode_dir
from narration_approval import narration_digest, check_narration_approval
from voice_review import (sha256_file, read_json, review_configuration_sha256,
                          check_alignment_for_objective, check_signal_metrics,
                          confirmed_review_failures, check_not_performed_review)

SOURCE = "minimax-audio-turbo"
VARIANT = "minimax-warm-bestie"
PROFILE_PATH = PROJECT_DIR / "references/daily-tts-profile.json"


def is_minimax(content: dict) -> bool:
    return content.get("VOICE_SOURCE") == SOURCE


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def profile_errors(content: dict) -> list[str]:
    """Validate the episode's pinned profile; old episodes keep their own engine."""
    if not is_minimax(content):
        return []
    wanted = {"VOICE_VERSION": "speech-2.8-turbo",
              "VOICE_ID": "Chinese (Mandarin)_Warm_Bestie",
              "TTS_SPEED": 1.2, "TTS_VOLUME": 5, "TTS_PITCH": 0,
              "AUDIO_SPEED": 1.0, "VOICE_PAUSE_POLICY": "preserve-source-v1",
              "LOUDNESS_TARGET_LUFS": -19.8, "LOUDNESS_TRUE_PEAK_DB": -1.5}
    return [f"Daily MiniMax requires {key}={value!r}; got {content.get(key)!r}."
            for key, value in wanted.items() if content.get(key) != value]


def prepared_text(content: dict) -> str:
    sentences = content.get("NARRATION_SENTENCES", [])
    cues = content.get("CUE_DEFS", [])
    if not sentences or len(sentences) != len(cues):
        raise ValueError("Prepare complete narration and matching cues before MiniMax.")
    paragraphs: list[str] = []
    previous = None
    for sentence, cue in zip(sentences, cues):
        if not isinstance(sentence, str) or not sentence.strip():
            raise ValueError("MiniMax narration contains an empty sentence.")
        chapter = cue.get("chapter", "")
        if not paragraphs or chapter != previous:
            paragraphs.append(sentence.strip())
        else:
            paragraphs[-1] += sentence.strip()
        previous = chapter
    # One complete narration, paragraph boundaries at actual stories. No aliases,
    # forced breathing tags, per-short-sentence generation or Qwen chunk limits.
    return "\n\n".join(paragraphs) + "\n"


def prepare_handoff(episode: Path, content: dict) -> dict:
    from minimax_synthesis import final_script_errors
    errors = profile_errors(content) + final_script_errors(episode, content)
    if errors:
        raise ValueError("\n".join(errors))
    profile = read_json(PROFILE_PATH)
    text = prepared_text(content)
    folder = episode / "input/minimax"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "narration.txt").write_text(text, encoding="utf-8")
    handoff = {"version": 1, "episodeDate": episode.name, "profile": profile,
               "narrationSha256": narration_digest(content),
               "voiceConfigurationSha256": review_configuration_sha256(content),
               "textFile": "input/minimax/narration.txt", "textSha256": text_hash(text),
               "audioInbox": "input/minimax/generated.mp3"}
    write_json(folder / "handoff.json", handoff)
    # This is an external, whole-narration manifest, not a local-Qwen seed receipt.
    manifest = {"version": 3, "episodeDate": episode.name, "voiceSource": SOURCE,
                "generationMode": "whole-narration", "narrationSha256": narration_digest(content),
                "textSha256": text_hash(text), "chunks": [{"chunkId": "minimax-full",
                "text": text.strip(), "charCount": len(text.strip()),
                "sentenceIndexes": list(range(len(content["NARRATION_SENTENCES"])))}]}
    write_json(episode / "input/tts_chunks.json", manifest)
    settings = {"model": profile["model"], "voiceId": profile["voiceId"],
                "voiceSetting": profile["voiceSetting"], "downloadVariant": profile["downloadVariant"],
                "verification": "fill-from-observed-ui-or-user-declaration", "evidence": ""}
    write_json(folder / "settings-example.json", settings)
    instructions = f"""# 本期日报 MiniMax 音频交接

使用 https://www.minimax.cn/audio/text-to-speech 。一次粘贴本目录 narration.txt 全文。
模型 speech-2.8-turbo；音色 温暖闺蜜（Chinese (Mandarin)_Warm_Bestie）；
语速 1.2；音量 5；声调 0。直接生成正式配音，不另做试听。
优先官方 MP3(无水印) 下载，将原件放到本目录 generated.mp3，或把下载文件路径交给制作 AI。

Codex 登录不随项目共享。WorkBuddy/其他制作环境能操作用户已登录的浏览器时直接生成；
没有MiniMax标签页时，先主动打开上面的Audio地址检查实际页面；只盘点现有标签不算尝试。
只有目标页面实测要求登录/被阻挡，或工具清单确实没有浏览器能力时，才提供手动交接。
不反复等登录，不偷偷换回 Qwen，不升级 HD，不把 Audio 声贝当 API 余额。

每期最多一次MiniMax合成，网页/API/手动/局部补句/重试共用一次额度；换会话或修订不重置。
先运行 minimax_synthesis.py --date {episode.name} --status，已有音频只下载/导入/复用。
生成前从已确认终稿导出本目录全文，运行同脚本 --prepare-submission。
浏览器只能读取 submission.json 的 text 字段填入，禁止从聊天回忆手写旧稿。
填入后读取网页文本框的完整实际值、核对固定参数，保存网页全文及真实参数回执；
紧接唯一点击前运行 --commit-submit --route browser --web-text-file 本目录/web-text.txt --settings-record 本目录/settings.json。
检查不匹配就在消费前修网页文本；登记后只点一次，超时/失败不再点“重新生成”。
具体实际尝试记录与命令见项目 references/minimax-daily-workflow.md，用户不需要填写这些内部文件。

制作 AI 复制 settings-example.json 为 settings.json，填写真实 observation：
verification 为 observed-ui 或 user-declared；evidence 为实际界面截图路径/用户说明。
不能把示例或文件名当模型/倍率的已核验回执，不要求用户自己填 JSON。
参数与音频无法从 MP3 反推，手动来源如实记用户声明，不冒充 UI 核验。

制作 AI 导入命令（只处理音频，不生成或扣声贝）：
powershell -ExecutionPolicy Bypass -File scripts/run_python.ps1 scripts/daily_minimax_tts.py --date {episode.name} --import-audio "实际下载路径" --route manual --settings-record "{folder / 'settings.json'}"

然后沿用 align_voiceover.py → analyze_voice_prosody.py（MiniMax 无需 --audition）→
review_voice_objective.py → build_timeline.py / generate_captions.py → 原渲染与终检。
字幕仍取确认稿，时间取真实音频。保留原件、正常气息与停顿；不叠加旧 1.06 倍速或固定 2.5 增益。
"""
    (folder / "README.md").write_text(instructions, encoding="utf-8")
    from minimax_synthesis import status as synthesis_status
    budget = synthesis_status(episode)
    return {"status": "prepared", "handoff": str(folder / "README.md"),
            "text": str(folder / "narration.txt"), "synthesisPerformed": False,
            "canSynthesize": budget["canSynthesize"], "synthesisBudget": budget}


def handoff_errors(episode: Path, content: dict) -> list[str]:
    errors = profile_errors(content) + check_narration_approval(content, episode)
    try:
        handoff = read_json(episode / "input/minimax/handoff.json")
        if handoff.get("episodeDate") != episode.name or handoff.get("narrationSha256") != narration_digest(content):
            errors.append("MiniMax handoff is stale for this episode/narration.")
        if handoff.get("voiceConfigurationSha256") != review_configuration_sha256(content):
            errors.append("MiniMax handoff settings changed; prepare again before generating.")
        text = (episode / "input/minimax/narration.txt").read_text(encoding="utf-8")
        if handoff.get("textSha256") != text_hash(text) or text != prepared_text(content):
            errors.append("MiniMax handoff text differs from the approved narration.")
        manifest = read_json(episode / "input/tts_chunks.json")
        if (manifest.get("voiceSource") != SOURCE or manifest.get("generationMode") != "whole-narration"
                or manifest.get("narrationSha256") != narration_digest(content)
                or manifest.get("textSha256") != text_hash(text)):
            errors.append("MiniMax generation manifest is stale or belongs to local Qwen.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"MiniMax handoff is missing/invalid: {exc}")
    return errors


def settings_errors(settings: dict, content: dict) -> list[str]:
    expected = {"model": content["VOICE_VERSION"], "voiceId": content["VOICE_ID"],
                "voiceSetting": {"speed": content["TTS_SPEED"], "vol": content["TTS_VOLUME"],
                                 "pitch": content["TTS_PITCH"]}, "downloadVariant": "MP3(无水印)"}
    errors = [f"MiniMax producer settings differ: {key}." for key, value in expected.items()
              if settings.get(key) != value]
    if settings.get("verification") not in {"observed-ui", "user-declared", "api-response"} or not str(settings.get("evidence", "")).strip():
        errors.append("Record actual UI/API evidence or the user's generation declaration; the example is not evidence.")
    return errors


def measure_loudness(audio: Path) -> dict:
    from process_voiceover import find_binary
    result = subprocess.run([str(find_binary("ffmpeg.exe")), "-hide_banner", "-nostdin", "-i", str(audio),
                             "-map", "0:a:0", "-vn", "-af", "loudnorm=I=-19.8:TP=-1.5:LRA=11:print_format=json",
                             "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    blocks = re.findall(r'\{\s*"input_i".*?\}', result.stderr, re.S)
    if result.returncode or not blocks:
        raise ValueError("Cannot measure MiniMax audio loudness: " + result.stderr[-1200:])
    measured = json.loads(blocks[-1])
    values = {"integratedLufs": float(measured["input_i"]), "truePeakDb": float(measured["input_tp"])}
    if not all(math.isfinite(value) for value in values.values()):
        raise ValueError("MiniMax audio is silent or has invalid loudness.")
    return values


def import_audio(episode: Path, content: dict, source: Path, route: str, settings_path: Path) -> dict:
    from process_voiceover import find_binary
    from review_voice_objective import measure_signal
    errors = handoff_errors(episode, content)
    settings = read_json(settings_path)
    errors.extend(settings_errors(settings, content))
    if errors:
        raise ValueError("\n".join(errors))
    if not source.is_file():
        raise ValueError(f"Missing generated audio: {source}")
    original_hash = sha256_file(source)
    generation_path = episode / "data/minimax-generation.json"
    final = episode / "public/voiceover/final_voice.mp3"
    if generation_path.exists() and final.exists():
        previous = read_json(generation_path)
        if (previous.get("originalSha256") == original_hash and previous.get("settings") == settings
                and previous.get("voiceConfigurationSha256") == review_configuration_sha256(content)
                and previous.get("narrationSha256") == narration_digest(content)
                and previous.get("finalSha256") == sha256_file(final)):
            return {"status": "reused", "audio": str(final), "synthesisPerformed": False}
        raise ValueError("A different formal audio already exists; use a separate revision, do not overwrite approved audio.")
    if final.exists():
        raise ValueError("Formal audio already exists without a matching MiniMax receipt; use a separate revision.")
    signal, decode_errors = measure_signal(source)
    if decode_errors:
        raise ValueError("\n".join(decode_errors))
    raw = episode / "input/minimax" / f"original-{original_hash[:16]}{source.suffix.lower()}"
    raw.parent.mkdir(parents=True, exist_ok=True)
    if raw.resolve() != source.resolve():
        shutil.copy2(source, raw)
    before = measure_loudness(raw)
    target, ceiling = float(content["LOUDNESS_TARGET_LUFS"]), float(content["LOUDNESS_TRUE_PEAK_DB"])
    gain_db = min(target - before["integratedLufs"], ceiling - before["truePeakDb"] - 0.3)
    final.parent.mkdir(parents=True, exist_ok=True)
    temporary = final.with_name("minimax-import-pending.mp3")
    subprocess.run([str(find_binary("ffmpeg.exe")), "-hide_banner", "-nostdin", "-v", "error", "-y",
                    "-i", str(raw), "-map", "0:a:0", "-vn", "-af", f"volume={gain_db:.6f}dB",
                    "-c:a", "libmp3lame", "-b:a", "128k", str(temporary)], check=True, timeout=60)
    after = measure_loudness(temporary)
    final_signal, errors = measure_signal(temporary)
    if after["truePeakDb"] > ceiling + 0.05:
        errors.append("Constant-gain export exceeded the true-peak ceiling; keep the original and repair export.")
    if abs(final_signal["durationSec"] - signal["durationSec"]) > 0.05:
        errors.append("Imported audio changed duration; no speed/pause edits are permitted.")
    if errors:
        temporary.unlink(missing_ok=True)
        raise ValueError("\n".join(errors))
    temporary.replace(final)
    generation = {"version": 1, "episodeDate": episode.name, "route": route, "voiceSource": SOURCE,
                  "settings": settings, "sourceFile": str(source.resolve()), "originalFile": str(raw.resolve()),
                  "originalSha256": original_hash, "finalSha256": sha256_file(final),
                  "narrationSha256": narration_digest(content),
                  "voiceConfigurationSha256": review_configuration_sha256(content),
                  "downloadVariant": "MP3(无水印)", "importedAt": datetime.now().astimezone().isoformat(),
                  "note": "Operator evidence is retained; the MP3 cannot independently prove synthesis parameters."}
    write_json(generation_path, generation)
    analysis = {"version": 3, "episodeDate": episode.name, "audioFile": "voiceover/final_voice.mp3",
                "voiceSource": SOURCE, "voiceId": content["VOICE_ID"], "voiceVersion": content["VOICE_VERSION"],
                "speed": 1.0, "synthesisSpeed": content["TTS_SPEED"], "synthesisVolume": content["TTS_VOLUME"],
                "pausePolicy": "preserve-source-v1", "loudnessTargetLufs": target, "loudnessTruePeakDb": ceiling,
                "constantGainDb": gain_db, "sourceLoudness": before, "finalLoudness": after,
                "sourceSignal": signal, "finalSignal": final_signal,
                "finalDurationMs": round(final_signal["durationSec"] * 1000),
                "narrationSha256": narration_digest(content), "chunks": [],
                "timestampNote": "External audio; real forced alignment is required, no guessed sentence timings."}
    write_json(episode / "data/audio_analysis.json", analysis)
    write_json(episode / "data/audio-manifest.json", generation | {"audioFile": "voiceover/final_voice.mp3"})
    write_json(episode / "data/active-voice-variant.json", {"episodeDate": episode.name,
               "activeVoiceVariant": VARIANT, "voiceSource": SOURCE})
    from minimax_synthesis import record_existing_result
    record_existing_result(episode, generation_path)
    return {"status": "imported", "audio": str(final), "durationMs": analysis["finalDurationMs"],
            "synthesisPerformed": False, "needsForcedAlignment": True}


def objective_inputs(episode: Path) -> dict[str, Path]:
    generation = read_json(episode / "data/minimax-generation.json")
    return {"final": episode / "public/voiceover/final_voice.mp3",
            "boundaries": episode / "public/voiceover/final_voice-boundaries.json",
            "analysis": episode / "data/audio_analysis.json", "generation": episode / "data/minimax-generation.json",
            "handoff": episode / "input/minimax/handoff.json", "text": episode / "input/minimax/narration.txt",
            "chunks": episode / "input/tts_chunks.json", "original": Path(generation["originalFile"]),
            "prosody": episode / "data/voice_prosody.json"}


def artifact_errors(episode: Path, content: dict) -> list[str]:
    errors = handoff_errors(episode, content)
    try:
        generation = read_json(episode / "data/minimax-generation.json")
        errors.extend(settings_errors(generation["settings"], content))
        if generation.get("voiceSource") != SOURCE or generation.get("episodeDate") != episode.name:
            errors.append("MiniMax import receipt belongs to a different engine/episode.")
        for key, value in (("narrationSha256", narration_digest(content)),
                           ("voiceConfigurationSha256", review_configuration_sha256(content)),
                           ("finalSha256", sha256_file(episode / "public/voiceover/final_voice.mp3")),
                           ("originalSha256", sha256_file(Path(generation["originalFile"])))):
            if generation.get(key) != value:
                errors.append(f"MiniMax import receipt has a stale {key}.")
        analysis = read_json(episode / "data/audio_analysis.json")
        if (analysis.get("voiceSource") != SOURCE or analysis.get("speed") != 1.0
                or analysis.get("pausePolicy") != "preserve-source-v1"
                or analysis.get("synthesisSpeed") != content["TTS_SPEED"]
                or analysis.get("synthesisVolume") != content["TTS_VOLUME"]):
            errors.append("MiniMax postprocess parameters changed or an extra local speed was applied.")
        if analysis.get("finalLoudness", {}).get("truePeakDb", 0) > content["LOUDNESS_TRUE_PEAK_DB"] + 0.05:
            errors.append("MiniMax final loudness exceeds the true-peak ceiling.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"MiniMax imported audio is missing/invalid: {exc}")
    return errors


def measured_errors(episode: Path, content: dict, paths: dict, signal: dict) -> list[str]:
    errors = artifact_errors(episode, content) + check_signal_metrics(signal)
    bounds = read_json(paths["boundaries"])
    errors.extend(check_alignment_for_objective(bounds, content, sha256_file(paths["final"])))
    duration = signal["durationSec"]
    sentences = bounds.get("sentences", [])
    if any(not 0 <= float(s["startMs"]) < float(s["endMs"]) <= duration * 1000 + 100 for s in sentences):
        errors.append("MiniMax sentence timing lies outside actual decoded audio.")
    if sentences and duration * 1000 - sentences[-1]["endMs"] > 2000:
        errors.append("MiniMax audio has an unexplained long tail; inspect content/download variant.")
    prosody = read_json(paths["prosody"])
    for label in ("final", "boundaries"):
        item = prosody.get("files", {}).get(label, {})
        if item.get("sha256") != sha256_file(paths[label]) or Path(item.get("path", "")).resolve() != paths[label].resolve():
            errors.append(f"MiniMax prosody has a stale {label} binding.")
    wanted = [(i, s["startMs"], s["endMs"]) for i, s in enumerate(sentences)]
    actual = [(w.get("sentenceIndex"), w.get("startMs"), w.get("endMs")) for w in prosody.get("windows", [])]
    if not wanted or actual != wanted or prosody.get("version") != 1:
        errors.append("MiniMax prosody must cover every actual aligned sentence.")
    if abs(duration - float(prosody.get("summary", {}).get("final", {}).get("durationSec", -1))) > 0.25:
        errors.append("MiniMax prosody duration differs from actual decoding.")
    if prosody.get("confirmedDefects", []) != []:
        errors.append("MiniMax prosody has an unresolved confirmed defect.")
    flags = prosody.get("flags")
    if not isinstance(flags, list) or any(not isinstance(flag, dict) or not flag.get("id") for flag in flags):
        errors.append("MiniMax measured prosody warnings are missing/invalid.")
    return errors


def run_review(episode: Path, content: dict, reason: str) -> dict:
    from review_voice_objective import measure_signal, backup_review
    paths = objective_inputs(episode)
    listen_path = episode / "data/voice_listen_review.json"
    if listen_path.exists():
        existing = read_json(listen_path)
        failures = confirmed_review_failures(existing)
        if failures:
            raise ValueError("\n".join(failures))
        if existing.get("status") == "passed" and existing.get("finalSha256") == sha256_file(paths["final"]):
            raise ValueError("Reuse the existing real listen; do not overwrite it as unavailable.")
    signal, errors = measure_signal(paths["final"])
    errors += measured_errors(episode, content, paths, signal) if not errors else artifact_errors(episode, content)
    flags = read_json(paths["prosody"]).get("flags", [])
    report = {"version": 1, "episodeDate": episode.name, "voiceSource": SOURCE,
              "status": "failed" if errors else "passed", "errors": errors, "signal": signal,
              "narrationSha256": narration_digest(content),
              "voiceConfigurationSha256": review_configuration_sha256(content),
              "inputs": {key: {"path": str(path.resolve()), "sha256": sha256_file(path)} for key, path in paths.items()},
              "candidateFlagIds": [flag["id"] for flag in flags],
              "limitations": "System-voice producer provenance, decoding, content and timed prosody are measured. No clone identity, audition, emotion or subjective listen is claimed."}
    objective_path = episode / "data/voice_objective_review.json"
    backup_review(episode, objective_path)
    backup_review(episode, listen_path)
    write_json(objective_path, report)
    record = {"version": 2, "status": "not-performed", "episodeDate": episode.name, "variant": VARIANT,
              "finalAudio": str(paths["final"].resolve()), "finalSha256": sha256_file(paths["final"]),
              "fullListenCompleted": False, "comparedWithReference": False,
              "capability": {"audioPerceptionAvailable": False, "reason": reason},
              "checks": {}, "chunkReviews": [], "boundaryReviews": [], "confirmedDefects": [],
              "objectiveReviewSha256": sha256_file(objective_path),
              "naturalnessReview": {"diagnosticSha256": sha256_file(paths["prosody"]),
                    "playbackMethod": "not-performed", "sentenceReviews": [], "flagReviews": []}}
    write_json(listen_path, record)
    return {"status": report["status"], "errors": errors, "audioPerceptionStatus": "not-performed"}


def check_episode(episode: Path, content: dict) -> list[str]:
    errors = artifact_errors(episode, content)
    try:
        paths = objective_inputs(episode)
        report_path = episode / "data/voice_objective_review.json"
        report = read_json(report_path)
        listen = read_json(episode / "data/voice_listen_review.json")
        errors.extend(confirmed_review_failures(listen))
        if (report.get("status") != "passed" or report.get("errors") != []
                or report.get("voiceSource") != SOURCE or report.get("episodeDate") != episode.name
                or report.get("narrationSha256") != narration_digest(content)
                or report.get("voiceConfigurationSha256") != review_configuration_sha256(content)):
            errors.append("MiniMax objective QA is stale or has not passed.")
        if listen.get("objectiveReviewSha256") != sha256_file(report_path):
            errors.append("MiniMax perception record is stale for current objective QA.")
        if listen.get("status") == "not-performed":
            errors.extend(check_not_performed_review(listen))
        elif listen.get("status") != "passed" or listen.get("fullListenCompleted") is not True:
            errors.append("MiniMax actual listening record has not passed.")
        else:
            from voice_naturalness import check_naturalness_review
            errors.extend(check_naturalness_review(read_json(paths["prosody"]), listen.get("naturalnessReview", {})))
            if any(listen.get("checks", {}).get(key) is not True for key in
                   ("sameVoiceThroughout", "naturalPhrasing", "pronunciationPassed")):
                errors.append("MiniMax real listening must cover voice consistency, phrasing and pronunciation.")
        if (listen.get("episodeDate") != episode.name or listen.get("variant") != VARIANT
                or listen.get("finalSha256") != sha256_file(paths["final"])
                or Path(listen.get("finalAudio", "")).resolve() != paths["final"].resolve()
                or listen.get("naturalnessReview", {}).get("diagnosticSha256") != sha256_file(paths["prosody"])):
            errors.append("MiniMax perception record belongs to another audio or diagnostics.")
        for label, path in paths.items():
            item = report.get("inputs", {}).get(label, {})
            if item.get("sha256") != sha256_file(path) or Path(item.get("path", "")).resolve() != path.resolve():
                errors.append(f"MiniMax QA has a stale {label} binding.")
        errors.extend(measured_errors(episode, content, paths, report.get("signal", {})))
        if report.get("candidateFlagIds") != [f["id"] for f in read_json(paths["prosody"]).get("flags", [])]:
            errors.append("MiniMax objective QA lost measured prosody warnings.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"MiniMax measured QA is missing/invalid: {exc}")
    return list(dict.fromkeys(errors))


def main() -> None:
    from narration_review import load_content
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--import-audio", type=Path)
    action.add_argument("--check", action="store_true")
    parser.add_argument("--route", choices=("browser", "manual", "api"), default="manual")
    parser.add_argument("--settings-record", type=Path)
    args = parser.parse_args()
    episode = resolve_episode_dir(date_value=args.date)
    content = load_content(episode / "script/content.py")
    if not is_minimax(content):
        raise SystemExit("This episode is not on the daily MiniMax profile; retain its existing engine.")
    try:
        if args.check:
            errors = check_episode(episode, content)
            result = {"status": "failed" if errors else "passed", "errors": errors}
        else:
            if not args.settings_record:
                parser.error("--settings-record is required for observed/user-declared generation metadata.")
            result = import_audio(episode, content, args.import_audio.resolve(), args.route, args.settings_record)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if result["status"] == "failed":
            raise SystemExit(1)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
