"""Review the deliverable draft before user approval, without manufacturing a lock."""
import argparse
import hashlib
import json

from episode_paths import resolve_episode_dir
from release_check import validate_title_candidates
from review_narration import load_content, review_episode


def review_draft(episode):
    from workflow_integrity import episode_issues
    if integrity := episode_issues(episode):
        return {'status': 'failed', 'stage': 'draft-not-user-approval', 'errors': integrity}
    errors, narration = review_episode(episode, draft=True)
    content = load_content(episode / 'script/content.py')
    title_errors, titles = validate_title_candidates(episode, content, draft=True)
    errors.extend(title_errors)
    from topic_motion_search import check_search, context_search_suggestions
    motion_errors = check_search(episode, vars(content))
    errors.extend(motion_errors)
    suggestions = context_search_suggestions(episode, vars(content)) if not motion_errors else []
    draft_path = episode / 'input/narration-ai-draft.txt'
    if not draft_path.is_file():
        errors.append('Save the complete narration-ai-draft.txt before handoff.')
    elif ''.join(draft_path.read_text(encoding='utf-8').split()) != ''.join(''.join(getattr(content, 'NARRATION_SENTENCES', [])).split()):
        errors.append('The delivered draft differs from the reviewed NARRATION_SENTENCES.')
    hashes = {}
    for relative in ['input/narration-ai-draft.txt', 'script/content.py', 'data/narration_review.json', 'data/title_candidates.json']:
        path = episode / relative
        if path.is_file():
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return {'status': 'failed' if errors else 'passed', 'stage': 'draft-not-user-approval',
            'errors': errors, 'narration': narration, 'titles': titles, 'files': hashes,
            'editorialSuggestions': suggestions}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--date')
    parser.add_argument('--episode-dir')
    args = parser.parse_args()
    episode = resolve_episode_dir(args.episode_dir, args.date)
    result = review_draft(episode)
    output = episode / 'qa/draft-gate.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))
    if result['errors']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
