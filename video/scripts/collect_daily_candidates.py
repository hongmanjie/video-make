"""Collect available public feed leads, with honest coverage and bounded requests."""
from __future__ import annotations
import argparse, json, hashlib, concurrent.futures, urllib.request
from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
import re, html

PROJECT = Path(__file__).resolve().parents[1]


X_HOSTS = {'x.com', 'www.x.com', 'mobile.x.com', 'twitter.com', 'www.twitter.com', 'mobile.twitter.com'}


def parse_feed(raw, feed, allow_x=False):
    root = ET.fromstring(raw)
    entries = root.findall('.//item') or root.findall('{http://www.w3.org/2005/Atom}entry')
    results = []
    for entry in entries:
        def value(name):
            node = entry.find(name)
            if node is None: node = entry.find('{http://www.w3.org/2005/Atom}'+name)
            return (node.text or '').strip() if node is not None else ''
        url = value('link')
        if not url:
            link = entry.find('{http://www.w3.org/2005/Atom}link')
            url = link.get('href', '') if link is not None else ''
        host = (urlparse(url).hostname or '').lower()
        if urlparse(url).scheme not in ('https', 'http') or (host in X_HOSTS and not allow_x): continue
        stamp = value('pubDate') or value('published') or value('updated')
        try:
            when = parsedate_to_datetime(stamp) if ',' in stamp else datetime.fromisoformat(stamp.replace('Z','+00:00'))
            if when.tzinfo is None: when = None
        except (ValueError, TypeError): when = None
        excerpt = value('description') or value('summary') or value('content')
        linked_posts = list(dict.fromkeys(html.unescape(link) for link in re.findall(
            r'https://(?:www\.|mobile\.)?(?:x\.com|twitter\.com)/[A-Za-z0-9_]+/status/\d+', excerpt))) if allow_x else []
        results.append({'leadId': hashlib.sha256(url.encode()).hexdigest()[:16], 'title': html.unescape(value('title')), 'url': url,
                        'publishedAt': when.isoformat() if when else None, 'timestampRaw': stamp,
                        'discoverySource': feed['name'], 'feedRole': feed['role'],
                        'summary': html.unescape(re.sub(r'<[^>]+>', ' ', excerpt))[:1800],
                        'linkedXPosts': linked_posts, 'xOriginalRead': False,
                        'status': 'needs-original-post-read' if host in X_HOSTS else 'needs-research'})
    return results


def collect(feeds, now, hours=24, allow_x=False):
    def fetch(feed):
        try:
            request = urllib.request.Request(feed['url'], headers={'User-Agent':'AI-Daily-Research/1.0'})
            with urllib.request.urlopen(request, timeout=15) as response:
                raw = response.read(4_000_001)
            if len(raw) > 4_000_000: raise ValueError('Feed exceeds size limit')
            return {'feed': feed, 'status': 'read', 'items': parse_feed(raw,feed,allow_x)}
        except Exception as error:
            return {'feed':feed, 'status':'unavailable', 'reason': str(error)[:240], 'items':[]}
    coverage, leads, outside, seen = [], [], [], set()
    retention_hours = max(hours, 72)
    discarded_old, future_dated = 0, 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(fetch, feeds):
            coverage.append({k:v for k,v in result.items() if k != 'items'})
            for item in result['items']:
                if item['url'] in seen: continue
                seen.add(item['url'])
                stamp = datetime.fromisoformat(item['publishedAt']) if item['publishedAt'] else None
                if stamp is not None:
                    if stamp > now:
                        future_dated += 1
                        continue
                    if stamp < now-timedelta(hours=retention_hours):
                        discarded_old += 1
                        continue
                    if stamp < now-timedelta(hours=hours):
                        item['status'] = 'lookback-needs-first-coverage-check'
                        outside.append(item)
                        continue
                if stamp is None: item['status'] = 'needs-date-verification'
                leads.append(item)
    return {'checkedAt': now.isoformat(), 'windowHours':hours, 'status':'leads-only', 'coverage':coverage,
            'researchXPolicy': 'public-best-effort' if allow_x else 'not-requested',
            'lookbackHours': retention_hours, 'discardedOldLeads': discarded_old,
            'futureDatedLeads': future_dated,
            'leads':leads, 'outsideWindow':outside, 'nextStep':'AI editor reads original articles, searches missing channels, enriches fact cards, then news:rank; no TTS before user confirms narration.'}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--output', required=True); p.add_argument('--hours', type=int, default=24)
    p.add_argument('--include-x-leads', action='store_true', help='Keep discoverable X links as unread leads; this does not fetch X.')
    a=p.parse_args()
    if not 1 <= a.hours <= 168: p.error('--hours must be 1–168')
    feeds=json.loads((PROJECT/'references/daily-discovery-feeds.json').read_text(encoding='utf-8'))['feeds']
    result=collect(feeds,datetime.now(timezone.utc),a.hours,a.include_x_leads)
    path=Path(a.output); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'leads':len(result['leads']),'coverage':[(r['feed']['name'],r['status']) for r in result['coverage']]},ensure_ascii=False))

if __name__ == '__main__': main()
