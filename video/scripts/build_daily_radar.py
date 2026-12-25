"""Prepare bounded discovery targets for an AI researcher; never claim they were read."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parents[1]


def radar_plan(config: dict, now: datetime) -> dict:
    if now.utcoffset() is None:
        raise ValueError('The research window needs a timezone-aware time.')
    date = now.astimezone(ZoneInfo('Asia/Shanghai')).date().isoformat()
    return {
        'status': 'plan-only', 'checkedAt': None, 'plannedAt': now.isoformat(),
        'windowStart': (now-timedelta(hours=24)).isoformat(), 'windowEnd': now.isoformat(),
        'researchXPolicy': config['researchXPolicy'], 'productionXPolicy': config['productionXPolicy'],
        'accessBudget': config['accessBudget'],
        'people': [{**person, 'status': 'not-checked', 'latestPostRead': False,
                    'searchQueries': [f'{person["handle"]} AI model preview leak release',
                                      f'{person["displayName"]} {date} {" ".join(person["focus"][:2])}']}
                   for person in config['people']],
        'officialAccounts': [{**source, 'status': 'not-checked', 'latestPostRead': False}
                             for source in config.get('officialAccounts', [])],
        'companyChannels': config.get('companyChannels', []),
        'workflowId': config.get('workflowId'),
        'productionHandoff': {'scope': 'selected-pack-verification-once', 'accountRescan': False},
        'discoveryPages': [{**page, 'url': page.get('urlTemplate', page.get('url', '')).format(date=date),
                            'status': 'not-checked'} for page in config['discoveryPages']],
        'topicPools': config['topicPools'],
        'nextStep': 'AI reads accessible originals and matches attribution. Login/blocking is recorded per channel; one fallback then continue. This file is a plan, not coverage or approved facts.'
    }


def main():
    p=argparse.ArgumentParser(); p.add_argument('--output', required=True)
    p.add_argument('--now', help='Optional actual ISO timestamp for reproducible research windows')
    a=p.parse_args()
    now=datetime.fromisoformat(a.now.replace('Z','+00:00')) if a.now else datetime.now(ZoneInfo('Asia/Shanghai'))
    config=json.loads((PROJECT/'references/daily-source-radar.json').read_text(encoding='utf-8'))
    result=radar_plan(config,now)
    path=Path(a.output); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'status':result['status'],'people':len(result['people']),'output':str(path)},ensure_ascii=False))


if __name__=='__main__': main()
