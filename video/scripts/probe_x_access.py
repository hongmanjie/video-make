"""Bounded read-only X access diagnostics. Saves observations, never certifies news."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def probe(target: dict, output: Path, timeout: float, proxy: str | None) -> dict:
    name = target['name']
    if not re.fullmatch(r'[A-Za-z0-9_-]+', name):
        raise ValueError('Diagnostic names must be simple stable identifiers.')
    started = time.monotonic()
    result = {'name': name, 'url': target['url'], 'checkedAt': datetime.now(timezone.utc).isoformat(),
              'status': 'unavailable', 'httpStatus': None, 'newsVerified': False}
    headers = {'User-Agent': 'AI-Daily-Access-Probe/1.0 (read-only; bounded requests)',
               'Accept': 'application/json,text/html;q=0.9,*/*;q=0.5'}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http': proxy, 'https': proxy})) if proxy else urllib.request.build_opener()
    try:
        request = urllib.request.Request(target['url'], headers=headers)
        try:
            response = opener.open(request, timeout=timeout)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            result['httpStatus'] = response.code
            result['contentType'] = response.headers.get('Content-Type', '')
            result['finalUrl'] = response.geturl()
            raw = response.read(2_000_001)
        result['truncated'] = len(raw) > 2_000_000
        raw = raw[:2_000_000]
        text = raw.decode('utf-8', errors='replace')
        try:
            payload = json.loads(text)
        except ValueError:
            payload = None
        suffix = '.json' if payload is not None else '.txt'
        path = output / f'{name}{suffix}'
        path.write_bytes(raw)
        result.update(responseFile=str(path), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        if isinstance(payload, dict):
            result['jsonKeys'] = list(payload)[:20]
            result['serviceCode'] = payload.get('code')
            if isinstance(payload.get('message'), str):
                result['message'] = payload['message'][:250]
            post = next((payload[k] for k in ('tweet', 'status', 'data') if isinstance(payload.get(k), dict)), None)
            if post:
                result['postSummary'] = {key: post.get(key) for key in ('id', 'text', 'created_at', 'created_at_timestamp', 'url')}
                author = post.get('author') or post.get('user')
                if isinstance(author, dict):
                    result['postSummary']['author'] = {key: author.get(key) for key in ('id', 'name', 'screen_name', 'username')}
            result['resultCount'] = len(payload['results']) if isinstance(payload.get('results'), list) else None
        else:
            result['bodyExcerpt'] = re.sub(r'\s+', ' ', re.sub(r'<[^>]*>', ' ', text))[:400]
        result['status'] = 'response-received' if result['httpStatus'] == 200 else 'http-error'
    except Exception as error:
        result['error'] = str(error)[:350]
    result['seconds'] = round(time.monotonic() - started, 3)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--plan', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--timeout', type=float, default=12)
    parser.add_argument('--proxy', help='Optional explicitly supplied local proxy; never reads browser cookies.')
    args = parser.parse_args()
    targets = json.loads(Path(args.plan).read_text(encoding='utf-8'))
    if not isinstance(targets, list) or not 1 <= len(targets) <= 16:
        parser.error('Supply 1–16 diagnostic requests.')
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda target: probe(target, output, args.timeout, args.proxy), targets))
    report = {'status': 'observations-only', 'browserLoginTested': False, 'results': results}
    (output/'observations.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    for result in results:
        compact = {k: v for k, v in result.items() if k not in ('bodyExcerpt', 'postSummary')}
        if isinstance(result.get('postSummary'), dict):
            compact['postSummary'] = {**result['postSummary'], 'text': str(result['postSummary'].get('text') or '')[:300]}
        print(json.dumps(compact, ensure_ascii=False))


if __name__ == '__main__':
    main()
