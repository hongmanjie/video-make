"""Small, GPU-independent provenance checks for resumable Qwen generation."""
import hashlib
import json
import os
from pathlib import Path


def file_hash(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def signature(config, chunk, base_seed):
    value = {'config': config, 'text': chunk['text'], 'baseSeed': base_seed,
             'sentenceIndexes': chunk.get('sentenceIndexes', [])}
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def reusable(record, output, expected_signature, require_pass=True):
    if not isinstance(record, dict) or record.get('generationSignature') != expected_signature:
        return False
    if require_pass and record.get('rateCheck', {}).get('status') != 'passed':
        return False
    return (bool(record.get('seedAttempts')) and output.is_file() and output.stat().st_size > 0
            and record.get('outputSha256') == file_hash(output))


def atomic_write(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    os.replace(temporary, path)
