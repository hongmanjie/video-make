"""Rank AI-researched fact cards without equating official status to news value."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
from urllib.parse import urlparse
from datetime import datetime

STATUSES = {'confirmed', 'official-plan', 'attributed-statement', 'original-report', 'product-trace', 'leak', 'prediction'}
WEIGHTS = {'impact': 25, 'surprise': 20, 'audienceFit': 20, 'timeliness': 15, 'visualPotential': 10, 'discussion': 10}
ATTRIBUTED = STATUSES - {'confirmed'}


def api_text_errors(source, status):
    """A recorded provider text supports attribution, never a fabricated screenshot."""
    errors = []
    if status not in ATTRIBUTED:
        errors.append('API text alone supports an attributed announcement, not underlying confirmed-release status.')
    receipt = source.get('apiReceipt', {})
    if not isinstance(receipt, dict):
        return errors + ['API text needs its actual response receipt.']
    if receipt.get('httpStatus') != 200 or receipt.get('serviceCode') != 200:
        errors.append('API text needs an actual successful response.')
    for field in ('rawSha256', 'snapshotManifestSha256'):
        if not re.fullmatch(r'[0-9a-f]{64}', str(receipt.get(field, ''))):
            errors.append(f'API text needs actual {field}.')
    if not re.fullmatch(r'(?:daily-v2/latest/)?raw/[a-z0-9-]+-p[12]\.json', str(receipt.get('rawPath', ''))):
        errors.append('API text needs its retained raw response path.')
    url = urlparse(str(source.get('url', '')))
    match = re.fullmatch(r'/([A-Za-z0-9_]{1,15})/status/(\d{1,25})/?', url.path)
    if (url.scheme != 'https' or url.hostname not in {'x.com', 'www.x.com', 'twitter.com', 'www.twitter.com'}
            or not match or match[1].lower() != str(receipt.get('authorHandle', '')).lower()
            or match[2] != str(receipt.get('postId', ''))):
        errors.append('Bind the actual post author and ID; a watched account is not the author of every timeline item.')
    if source.get('originalPostRead') is not False or source.get('readMethod') != 'third-party-api-text':
        errors.append('Record the API text route without claiming an original-page or screenshot read.')
    return errors


def reported_claim_errors(source):
    """A read article may support an attributed report without pretending X was opened."""
    errors = []
    if source.get('readStatus') != 'opened-and-matched':
        errors.append('A reported claim needs the actual article read; snippets are discovery only.')
    for field in ('originalPublisher', 'originalUrl'):
        if not isinstance(source.get(field), str) or not source[field].strip():
            errors.append(f'A reported claim needs {field} to trace the quoted origin.')
    try:
        article = urlparse(str(source.get('url', '')))
        origin = urlparse(str(source.get('originalUrl', '')))
        if article.scheme not in ('https', 'http') or not article.hostname or article.hostname.lower() in {
                'x.com', 'www.x.com', 'mobile.x.com', 'twitter.com', 'www.twitter.com', 'mobile.twitter.com'}:
            errors.append('Use the actual readable report page for a reported claim, not an unread X URL.')
        if origin.scheme not in ('https', 'http') or not origin.hostname:
            errors.append('The quoted origin needs a real traceable URL.')
        stamp = datetime.fromisoformat(str(source.get('openedAt', '')).replace('Z', '+00:00'))
        if stamp.utcoffset() is None:
            raise ValueError('timezone missing')
    except ValueError:
        errors.append('Record valid report/origin URLs and the actual article-read time with timezone.')
    return errors


def claim_errors(card):
    if not isinstance(card, dict): return ['Candidate must be an object.']
    errors = []
    status = card.get('claimStatus')
    if status not in STATUSES: errors.append('Record the actual claimStatus.')
    sources = card.get('sources', [])
    if not isinstance(sources, list) or not sources: return errors + ['A traceable source is required.']
    origins = []
    for source in sources:
        if not isinstance(source, dict):
            errors.append('Malformed source record.')
            continue
        url = str(source.get('url', ''))
        if urlparse(url).scheme not in ('https', 'http', 'user-attachment'):
            errors.append('Source needs a real URL or user attachment identifier.')
        if not source.get('publisher') or not source.get('basis'):
            errors.append('Source publisher and actual supporting passage/observation are required.')
        if source.get('relation') in ('original', 'independent', 'user-screenshot'):
            origins.append(source)
        elif source.get('relation') == 'reported-claim':
            report_errors = reported_claim_errors(source)
            if status not in {'attributed-statement', 'original-report', 'leak', 'prediction'}:
                report_errors.append('A quoted report does not confirm the underlying release or product trace.')
            errors.extend(report_errors)
            if not report_errors:
                origins.append(source)
        elif source.get('relation') == 'api-text':
            # A confirmed event may retain API text as supplemental attribution,
            # while its release confirmation still requires a non-API origin.
            api_errors = api_text_errors(source, 'attributed-statement' if status == 'confirmed' else status)
            errors.extend(api_errors)
            if not api_errors and status != 'confirmed':
                origins.append(source)
    if not origins:
        errors.append('Reposts alone are discovery clues; trace their source before selecting.')
    if status in ATTRIBUTED:
        for field in ('attribution', 'qualifiedLead', 'observedFact', 'unconfirmedPart'):
            if not isinstance(card.get(field), str) or not card[field].strip():
                errors.append(f'Nonconfirmed news needs {field}; bare 据悉 is insufficient.')
        if card.get('attribution', '').strip() in ('据悉', '消息称', '网传'):
            errors.append('Name the reporter/person/product trace internally; do not use anonymous 据悉 as provenance.')
    if card.get('anonymousOnly') is True and card.get('originalEvidenceAvailable') is not True:
        errors.append('An anonymous assertion with no inspectable original evidence is deferred.')
    if card.get('alreadyUsed') is True and not card.get('newDevelopment'):
        errors.append('Previously used news needs a new development.')
    if not card.get('todayDelta') or not card.get('evidenceTarget'):
        errors.append('Specify the new development and an actual source evidence target.')
    return errors


def rank_cards(cards, maximum=5, minimum_score=55):
    if not isinstance(cards, list): raise ValueError('candidates must be an array')
    if not 1 <= maximum <= 5: raise ValueError('maximum must be 1–5')
    ranked, deferred = [], []
    for card in cards:
        errors = claim_errors(card)
        scores = card.get('newsValue', {}) if isinstance(card, dict) else {}
        if not isinstance(scores, dict): scores = {}
        for key in WEIGHTS:
            value = scores.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 5:
                errors.append(f'AI editor must score {key} from actual research (0–5).')
        if not isinstance(card, dict):
            deferred.append({'reason': errors}); continue
        if not str(card.get('eventId', '')).strip(): errors.append('An eventId is required for semantic deduplication.')
        if errors:
            deferred.append({**card, 'decision': 'deferred', 'reasons': errors}); continue
        score = round(sum(scores[key]*weight/5 for key, weight in WEIGHTS.items()), 2)
        ranked.append({**card, 'score': score})
    ranked.sort(key=lambda item: (-item['score'], str(item['eventId'])))
    selected, seen = [], set()
    for card in ranked:
        if card['eventId'] in seen:
            deferred.append({**card, 'decision': 'duplicate', 'reasons': ['Same event, not an independent second story.']})
        elif len(selected) >= maximum or card['score'] < minimum_score:
            deferred.append({**card, 'decision': 'deferred', 'reasons': ['Below current editorial cutoff or weaker than selected stories.']})
        else:
            seen.add(card['eventId']); selected.append({**card, 'decision': 'selected', 'priority': len(selected)+1})
    return {'status': 'selection-ready', 'selectedBy': 'ai-auto', 'selected': selected, 'otherCandidates': deferred,
            'note': 'Research and scores are supplied by the AI editor. This ranks cards; it does not certify facts or approve narration.'}


def validate_selection_claims(review, content=None):
    errors = []
    stories = review.get('selectedStories', []) if isinstance(review, dict) else []
    for index, story in enumerate(stories):
        claim = story.get('sourceClaim') if isinstance(story, dict) else None
        errors.extend(f'selectedStories[{index}]: {error}' for error in claim_errors(claim))
        if content is not None and isinstance(claim, dict) and claim.get('claimStatus') in ATTRIBUTED:
            chapter = str(story.get('chapter', ''))
            cues = content.get('CUE_DEFS', [])
            narration = content.get('NARRATION_SENTENCES', [])
            lines = [str(narration[i]) for i,cue in enumerate(cues) if isinstance(cue,dict) and str(cue.get('chapter'))==chapter and i<len(narration)]
            if not chapter or not any(str(claim.get('qualifiedLead','')).strip()==line.strip() for line in lines):
                errors.append(f'selectedStories[{index}]: qualifiedLead must bind an actual sentence in the corresponding chapter.')
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding='utf-8-sig'))
    result = rank_cards(payload.get('candidates', []))
    path = Path(args.output); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'selected': len(result['selected']), 'output': str(path)}, ensure_ascii=False))

if __name__ == '__main__': main()
