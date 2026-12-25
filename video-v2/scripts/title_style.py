"""Check the pinned title guide and records; prose quality still needs real review."""
import hashlib
import json
from datetime import datetime

from episode_paths import PROJECT_DIR


def heya_assets():
    root = PROJECT_DIR / 'references/heya-upstream'
    lock = json.loads((root / 'source-lock.json').read_text(encoding='utf-8'))
    files = {'skillSha256': root / 'SKILL.md', 'briefSha256': root / 'references/00-llm-brief.md'}
    errors = []
    for key, path in files.items():
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != lock.get(key):
            errors.append(f'Locked heya source missing or changed: {path.name}')
    return errors, {key: lock.get(key) for key in files}


def validate_heya_record(record, errors, *, automatic=False):
    candidates = record.get('candidates', [])
    if not isinstance(candidates, list) or not candidates:
        return
    # An explicit user title remains authoritative; no invented exception is allowed.
    user_title = all(isinstance(c, dict) and c.get('style') == 'user-provided' for c in candidates)
    if user_title:
        if not str(record.get('userInstruction', '')).strip():
            errors.append('User-provided titles need the actual userInstruction.')
        return
    if any(not isinstance(c, dict) or c.get('style') != 'heya-adapted' for c in candidates):
        errors.append('Generated publish titles must use the requested heya-adapted style, not two-line artwork titles.')
    if not (1 if automatic else 3) <= len(candidates) <= 5:
        errors.append('Record 1–5 internal title ideas; select automatically.' if automatic else 'Give 3–5 complete heya publish-title options with the initial draft.')
    source_errors, expected = heya_assets()
    errors.extend(source_errors)
    receipt = record.get('heyaSkill', {})
    if not isinstance(receipt, dict):
        receipt = {}
    for key, digest in expected.items():
        if str(receipt.get(key, '')).lower() != str(digest).lower():
            errors.append(f'Title guide reading record missing or stale: {key}')
    try:
        datetime.fromisoformat(str(receipt.get('readAt', '')).replace('Z', '+00:00'))
    except ValueError:
        errors.append('Title guide reading record needs an actual ISO readAt timestamp.')
