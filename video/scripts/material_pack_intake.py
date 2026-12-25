"""Bind one production review to one independent research pack; no network access."""
from __future__ import annotations
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path, PurePosixPath

WORKFLOW = 'independent-daily-v2'

def read_pack(path: Path) -> tuple[dict, str]:
    body = path.read_bytes()
    pack = json.loads(body.decode('utf-8-sig'))
    if pack.get('workflowId') != WORKFLOW or pack.get('schemaVersion') != 2:
        raise ValueError('Use a real independent v2 research pack; legacy packs remain on their own route')
    if pack.get('productionXPolicy') != 'material-pack-only':
        raise ValueError('The producer must not rescan X accounts')
    return pack, hashlib.sha256(body).hexdigest()

def continuity_errors(story: dict) -> list[str]:
    value = story.get('continuity')
    if value is None:
        return []
    if not isinstance(value, dict):
        return ['continuity must be an object or null']
    errors = []
    if not value.get('seriesId') or not value.get('todayDelta'):
        errors.append('A continuous story needs its seriesId and actual todayDelta')
    day = value.get('day')
    if day is not None and (isinstance(day, bool) or not isinstance(day, int) or day < 1
                            or not value.get('dayBasis')):
        errors.append('Day numbers need a positive integer and actual source passage/counter basis')
    if value.get('status') == 'day-unknown' and day is not None:
        errors.append('Unknown day must remain null')
    if value.get('action') == 'reset' and not value.get('source'):
        errors.append('A reset requires the actual reset source')
    if value.get('action') == 'reset':
        scope = value.get('resetScope')
        if scope not in {'usage', 'content', 'counter', 'unknown'}:
            errors.append('Reset object must be identified; quota reset is not a shipping-counter reset')
        elif scope == 'counter' and not value.get('resetBasis'):
            errors.append('Restarting a shipping counter needs actual counter-reset support')
    if day is not None and not value.get('source'):
        errors.append('A numbered progress update requires its actual supporting source')
    return errors

def pack_errors(pack: dict) -> list[str]:
    errors = []
    stories = pack.get('selectedStories', [])
    if not isinstance(stories, list) or not 1 <= len(stories) <= 5:
        return ['Research pack needs 1–5 selected stories']
    ids = set()
    for story in stories:
        if not isinstance(story, dict):
            errors.append('Selected story must be an object'); continue
        eid = story.get('eventId')
        if not isinstance(eid, str) or not eid.strip() or eid in ids:
            errors.append('Selected stories need unique eventIds')
        else:
            ids.add(eid)
        if not story.get('todayDelta') or not story.get('sources'):
            errors.append(f'{eid}: todayDelta and actual sources are required')
        errors.extend(f'{eid}: {error}' for error in continuity_errors(story))
    try:
        if datetime.fromisoformat(pack['generatedAtUtc'].replace('Z', '+00:00')).utcoffset() is None:
            raise ValueError('timezone missing')
        datetime.strptime(pack['issueDate'], '%Y-%m-%d')
    except (KeyError, ValueError, TypeError):
        errors.append('Record actual issue date and generated timestamp with timezone')
    return errors

def selected_event_ids(review: dict) -> list[str]:
    result = []
    for story in review.get('selectedStories', []):
        event_id = story.get('eventId') or story.get('sourceClaim', {}).get('eventId')
        if event_id:
            result.append(event_id)
    return result

def validate_review(episode: Path, selection: dict) -> list[str]:
    if selection.get('materialPackWorkflowId') != WORKFLOW:
        return []  # Existing user packs and historical episodes keep their original path.
    errors = []
    relative = PurePosixPath(str(selection.get('materialPackJson', '')))
    if relative.is_absolute() or '..' in relative.parts or '\\' in str(relative) or relative.parts[:1] != ('input',):
        return ['Independent pack path must remain inside this episode input/']
    path = episode.joinpath(*relative.parts)
    if path.is_symlink() or not path.resolve().is_relative_to((episode / 'input').resolve()):
        return ['Pack file escapes this episode input/']
    try:
        pack, digest = read_pack(path)
        errors.extend(pack_errors(pack))
    except (OSError, ValueError, TypeError) as error:
        return [str(error)]
    receipt = selection.get('materialPackReview', {})
    if receipt.get('status') != 'passed' or receipt.get('packSha256') != digest:
        errors.append('Complete one actual selected-pack review; modified pack invalidates its old receipt')
    if receipt.get('scope') != 'selected-pack-verification-once':
        errors.append('Production review must keep the selected-pack scope')
    if receipt.get('accountRescanPerformed') is not False:
        errors.append('The producer does not repeat the upstream X account scan')
    if not receipt.get('result') or not receipt.get('checkedAt'):
        errors.append('Record the actual single-pass findings and time, not only a passed label')
    selected = selected_event_ids(selection)
    if len(selected) != len(selection.get('selectedStories', [])) or len(selected) != len(set(selected)):
        errors.append('Each production story needs its distinct pack eventId')
    available = {story.get('eventId'): story for story in pack.get('selectedStories', []) + pack.get('alternatives', [])
                 if isinstance(story, dict) and isinstance(story.get('eventId'), str)}
    if not set(selected).issubset(available):
        errors.append('Selected stories must come from the supplied pack, not a new account scan')
    for event_id in selected:
        if event_id in available:
            errors.extend(f'{event_id}: {error}' for error in continuity_errors(available[event_id]))
    if set(receipt.get('verifiedEventIds', [])) != set(selected):
        errors.append('The single-pass review must bind exactly the final selected events')
    return errors

def attach(episode: Path, pack_path: Path) -> dict:
    pack, digest = read_pack(pack_path)
    errors = pack_errors(pack)
    if errors:
        raise ValueError('; '.join(errors))
    selection_path = episode / 'data/topic_selection.json'
    selection = json.loads(selection_path.read_text(encoding='utf-8-sig'))
    target = episode / 'input/independent-material-pack.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(pack_path.read_bytes())
    selection.update(materialPackWorkflowId=WORKFLOW, materialPackJson='input/independent-material-pack.json')
    old = selection.get('materialPackReview', {})
    if old.get('packSha256') != digest:
        selection['materialPackReview'] = {
            'status': 'needs_review', 'scope': 'selected-pack-verification-once',
            'packSha256': digest, 'checkedAt': '', 'verifiedEventIds': [],
            'accountRescanPerformed': False, 'result': ''}
    selection_path.write_text(json.dumps(selection, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return {'workflowId': WORKFLOW, 'packSha256': digest, 'status': selection['materialPackReview']['status'],
            'note': 'Integrity bound. This does not approve narration or certify the news facts.'}

def main():
    from episode_paths import PROJECT_DIR, validate_date
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', required=True)
    parser.add_argument('--pack', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    episode = PROJECT_DIR / validate_date(args.date)
    if args.check:
        selection = json.loads((episode / 'data/topic_selection.json').read_text(encoding='utf-8-sig'))
        errors = validate_review(episode, selection)
        result = {'status': 'failed' if errors else 'passed', 'errors': errors}
    elif args.pack:
        result = attach(episode, args.pack)
    else:
        parser.error('Use --pack to bind an actual pack or --check to validate its review')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get('status') == 'failed':
        raise SystemExit(1)

if __name__ == '__main__': main()
