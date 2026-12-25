"""Bind the final script to the real browser text and spend at most one request.

No browser action, speech generation, network call or credit spend occurs here.
The browser operator must commit immediately BEFORE its sole Generate click.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from episode_paths import resolve_episode_dir
from narration_approval import check_narration_approval, narration_digest

AUDIO_URL = "https://www.minimax.cn/audio/text-to-speech"
MAX_REQUESTS = 1
SOURCE = "minimax-audio-turbo"


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected an object: {path}")
    return value


def write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def primary_episode(episode: Path) -> Path:
    # A revision/resumed session shares its original episode's spending limit.
    for candidate in (episode, *episode.parents):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", candidate.name):
            return candidate
    raise ValueError("MiniMax spending requires a primary YYYY-MM-DD episode.")


def budget_path(episode: Path) -> Path:
    primary = primary_episode(episode)
    return primary.parent / "output/minimax-synthesis-budget" / f"{primary.name}.json"


def status(episode: Path) -> dict:
    path = budget_path(episode)
    if path.exists():
        try:
            record = read(path)
            # A corrupt/incomplete/crashed reservation cannot authorize a retry.
            if record.get("version") != 1 or record.get("maxRequests") != MAX_REQUESTS or record.get("requestsConsumed") != 1:
                raise ValueError("invalid reservation")
            return {"status": "already-used", "canSynthesize": False, "maxRequests": MAX_REQUESTS,
                    "requestsConsumed": 1, "record": str(path), "attempt": record,
                    "nextAction": "Recover/download/reuse the existing result; do not click Generate or switch routes."}
        except (OSError, ValueError, TypeError) as exc:
            return {"status": "unknown-spent", "canSynthesize": False, "record": str(path),
                    "reason": str(exc), "nextAction": "Inspect existing history/receipt; never reset the budget or automatically resubmit."}
    primary = primary_episode(episode)
    for evidence in (primary / "data/minimax-generation.json", primary / "data/audio-manifest.json"):
        if evidence.is_file():
            record = read(evidence)
            if record.get("voiceSource") == SOURCE and (record.get("originalSha256") or record.get("sourceFile")):
                return {"status": "existing-result", "canSynthesize": False, "maxRequests": MAX_REQUESTS,
                        "requestsConsumed": 1, "existingReceipt": str(evidence),
                        "nextAction": "Reuse the existing audio; this episode already used MiniMax."}
    # A downloaded original with no receipt is evidence of a potentially spent
    # request, not permission to draw a fresh candidate.
    originals = list((primary / "input/minimax").glob("original-*.mp3"))
    if originals:
        return {"status": "existing-result", "canSynthesize": False, "maxRequests": MAX_REQUESTS,
                "requestsConsumed": 1, "existingOriginals": [str(path) for path in originals],
                "nextAction": "Inspect and import the cached original; no automatic extra synthesis."}
    return {"status": "unused", "canSynthesize": True, "requestsConsumed": 0, "maxRequests": MAX_REQUESTS}


def save_consumed(episode: Path, facts: dict) -> dict:
    path = budget_path(episode)
    path.parent.mkdir(parents=True, exist_ok=True)
    value = {"version": 1, "episodeDate": primary_episode(episode).name,
             "maxRequests": MAX_REQUESTS, "requestsConsumed": 1,
             "recordedAt": datetime.now(timezone.utc).isoformat(), **facts}
    # Atomic create beats two agents/clickers racing on a check-then-write.
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise ValueError("This episode has already committed its one MiniMax request. Reuse its result.") from exc
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return value


def record_existing_result(episode: Path, receipt: Path | None = None) -> dict:
    current = status(episode)
    if current["status"] in {"already-used", "unknown-spent"}:
        return current
    source = receipt or Path(current.get("existingReceipt", ""))
    if not source.is_file():
        raise ValueError("A real existing MiniMax generation receipt is required; do not invent a consumed call.")
    record = read(source)
    if record.get("voiceSource") != SOURCE or not (record.get("originalSha256") or record.get("sourceFile")):
        raise ValueError("The supplied receipt does not identify an existing MiniMax audio result.")
    save_consumed(episode, {"operation": "adopt-existing-result", "route": record.get("route", "unknown"),
                  "existingReceipt": str(source.resolve()), "existingReceiptSha256": file_digest(source),
                  "originalSha256": record.get("originalSha256"),
                  "textBindingStatus": "historical receipt only; no invented before-click webpage verification",
                  "note": "At least one request was already used. No new synthesis was performed when recording this limit."})
    return status(episode)


def final_script_errors(episode: Path, content: dict) -> list[str]:
    errors = check_narration_approval(content, episode)
    try:
        record = read(episode / "data/narration_handoff.json")
        if record.get("narrationSha256") != narration_digest(content):
            errors.append("Final script handoff is stale: synchronize the approved edit before MiniMax.")
        expected = "\n\n".join(content.get("NARRATION_SENTENCES", [])) + "\n"
        actual = (episode / "script/旁白稿.txt").read_text(encoding="utf-8-sig")
        if actual != expected:
            errors.append("script/旁白稿.txt differs from the approved current sentences; do not submit an earlier draft.")
        for name in ("旁白稿.txt", "旁白稿.md"):
            text = (episode / "script" / name).read_text(encoding="utf-8-sig")
            if record.get("files", {}).get(name) != digest(text):
                errors.append(f"The handed-off final file changed without reconciliation: {name}.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"The final script bundle is missing/invalid: {exc}")
    return errors


def record_access(episode: Path, result: str, attempted_url: str | None, tool: str, evidence: str) -> dict:
    if not tool.strip() or not evidence.strip():
        raise ValueError("Record the actual tool and observed result; a guessed lack of login is not evidence.")
    if result not in {"available", "login-required", "page-blocked", "browser-tool-unavailable"}:
        raise ValueError("Unknown browser access result.")
    if result != "browser-tool-unavailable" and attempted_url != AUDIO_URL:
        raise ValueError("Opening/reading the actual Audio URL is required; tab inventory alone is not an access attempt.")
    value = {"version": 1, "episodeDate": primary_episode(episode).name,
             "result": result, "attemptedUrl": attempted_url, "tool": tool, "evidence": evidence,
             "recordedAt": datetime.now(timezone.utc).isoformat()}
    write(episode / "input/minimax/access.json", value)
    return value


def validate_access(episode: Path, route: str) -> list[str]:
    try:
        access = read(episode / "input/minimax/access.json")
        errors = []
        if access.get("episodeDate") != primary_episode(episode).name or not access.get("tool") or not access.get("evidence"):
            errors.append("MiniMax browser attempt is missing its actual episode/tool/evidence.")
        if access.get("result") != "browser-tool-unavailable" and access.get("attemptedUrl") != AUDIO_URL:
            errors.append("MiniMax access record only inventoried tabs; open/read the target page first.")
        if route == "browser" and access.get("result") != "available":
            errors.append("Browser synthesis needs an actually available MiniMax Audio page.")
        if route == "manual" and access.get("result") not in {"login-required", "page-blocked", "browser-tool-unavailable"}:
            errors.append("Do not ask for manual audio while the logged-in browser route is available.")
        return errors
    except (OSError, ValueError, TypeError) as exc:
        return [f"Actually try the Audio page or discover that browser tools are absent before asking for manual audio: {exc}"]


def normalize_web_text(text: str) -> str:
    # Only browser CRLF and surrounding whitespace are tolerated. Wording,
    # internal spaces, numbers, model names and punctuation must match exactly.
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def prepare_submission(episode: Path, content: dict) -> dict:
    from daily_minimax_tts import handoff_errors
    current = status(episode)
    if not current["canSynthesize"]:
        return current
    errors = final_script_errors(episode, content) + handoff_errors(episode, content)
    if errors:
        raise ValueError("\n".join(dict.fromkeys(errors)))
    text_path = episode / "input/minimax/narration.txt"
    text = text_path.read_text(encoding="utf-8")
    payload = {"version": 1, "episodeDate": primary_episode(episode).name,
               "text": text, "sourceFile": str(text_path.resolve()), "sourceFileSha256": file_digest(text_path),
               "narrationSha256": narration_digest(content),
               "handoffSha256": file_digest(episode / "input/minimax/handoff.json"),
               "finalReviewSha256": file_digest(episode / "data/narration_handoff.json"),
               "submissionTextSha256": digest(normalize_web_text(text)),
               "maxRequests": MAX_REQUESTS, "synthesisPerformed": False}
    path = episode / "input/minimax/submission.json"
    write(path, payload)
    return {"status": "ready-to-fill", "canSynthesize": True, "payload": str(path),
            "nextAction": "Read payload.text from this file, fill Audio, read back the complete field, verify settings, then commit immediately before ONE click."}


def commit_submission(episode: Path, content: dict, route: str,
                      web_text: str | None = None, settings: dict | None = None) -> dict:
    from daily_minimax_tts import handoff_errors, settings_errors
    if not status(episode)["canSynthesize"]:
        raise ValueError("MiniMax request budget already used/uncertain; downloading, importing or resuming never permits another synthesis.")
    errors = final_script_errors(episode, content) + handoff_errors(episode, content)
    if route in {"browser", "manual"}:
        errors += validate_access(episode, route)
    if errors:
        raise ValueError("\n".join(dict.fromkeys(errors)))
    payload_path = episode / "input/minimax/submission.json"
    payload = read(payload_path)
    source = episode / "input/minimax/narration.txt"
    expected = source.read_text(encoding="utf-8")
    bindings = {"episodeDate": primary_episode(episode).name, "narrationSha256": narration_digest(content),
                "sourceFile": str(source.resolve()), "sourceFileSha256": file_digest(source),
                "handoffSha256": file_digest(episode / "input/minimax/handoff.json"),
                "finalReviewSha256": file_digest(episode / "data/narration_handoff.json"),
                "submissionTextSha256": digest(normalize_web_text(expected)), "text": expected}
    if any(payload.get(key) != value for key, value in bindings.items()):
        raise ValueError("Submission snapshot is stale: prepare from the current approved final before spending anything.")
    if route == "browser":
        if web_text is None or normalize_web_text(web_text) != normalize_web_text(expected):
            raise ValueError("The actual webpage full text differs from the locked final. Replace the webpage text; do not click Generate.")
        if settings is None:
            raise ValueError("Verify actual model/voice/speed/volume before Generate.")
        errors = settings_errors(settings, content)
        if settings.get("verification") != "observed-ui":
            errors.append("A browser generation needs actual observed UI settings.")
        if errors:
            raise ValueError("\n".join(errors))
    elif route == "api":
        # This guard never enables/authorizes API spend. An already separately
        # authorized API operator must still send the exact final payload once.
        if web_text is None or normalize_web_text(web_text) != normalize_web_text(expected):
            raise ValueError("The actual API request text must match the locked final.")
        if settings is None or settings_errors(settings, content):
            raise ValueError("Record the separately authorized API settings and exact request body.")
    elif route != "manual":
        raise ValueError("Unknown synthesis route.")
    attempt = save_consumed(episode, {"operation": "committed-before-single-submit", "route": route,
                            "narrationSha256": narration_digest(content), "textSha256": payload["submissionTextSha256"],
                            "submittedText": expected, "submissionSnapshot": str(payload_path.resolve()),
                            "submissionSnapshotSha256": file_digest(payload_path),
                            "webTextVerification": "exact-full-field-match" if route == "browser" else
                              "exact-request-body-match" if route == "api" else "human-copies-the-locked-handoff",
                            "note": "No synthesis occurred in this script. This durable reservation permits only the immediate single click/request; no reset/retry/route switch."})
    return {"status": "committed", "performExactlyOneRequestNow": True,
            "requestsConsumed": 1, "attemptRecord": str(budget_path(episode)), "attempt": attempt}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--status", action="store_true")
    action.add_argument("--record-existing", action="store_true")
    action.add_argument("--record-access", choices=("available", "login-required", "page-blocked", "browser-tool-unavailable"))
    action.add_argument("--prepare-submission", action="store_true")
    action.add_argument("--commit-submit", action="store_true")
    parser.add_argument("--attempted-url")
    parser.add_argument("--tool")
    parser.add_argument("--evidence")
    parser.add_argument("--route", choices=("browser", "manual", "api"), default="browser")
    parser.add_argument("--web-text-file", type=Path)
    parser.add_argument("--settings-record", type=Path)
    args = parser.parse_args()
    episode = resolve_episode_dir(date_value=args.date)
    try:
        if args.status:
            result = status(episode)
        elif args.record_existing:
            result = record_existing_result(episode)
        elif args.record_access:
            result = record_access(episode, args.record_access, args.attempted_url,
                                   args.tool or "", args.evidence or "")
        else:
            from narration_review import load_content
            content = load_content(episode / "script/content.py")
            if content.get("VOICE_SOURCE") != SOURCE:
                raise ValueError("This guard is for the daily MiniMax profile only.")
            if args.prepare_submission:
                result = prepare_submission(episode, content)
            else:
                text = args.web_text_file.read_text(encoding="utf-8-sig") if args.web_text_file else None
                settings = read(args.settings_record) if args.settings_record else None
                result = commit_submission(episode, content, args.route, text, settings)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
