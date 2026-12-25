"""One relevant source, one decision; motion is useful only for the actual claim."""
from urllib.parse import urlparse
POLICY='selected-source-media-v2'
PRIORITIES={'original-video':1,'official-animation':2,'source-animation':2,'x-image':3,'source-image':3,'x-post':4,'interaction-recording':5,'official-text':6,'source-text':6}
KINDS=tuple(PRIORITIES)
def kind(candidate,source_url):
    name=candidate.get('kind');host=(urlparse(source_url).hostname or '').lower()
    if name=='video':return 'original-video'
    if name=='animated-image':return 'source-animation'
    if name=='player-or-interactive':return 'interaction-recording'
    return 'x-image' if host in {'x.com','twitter.com','www.x.com','www.twitter.com'} else 'source-image'
def rank(selection,goal=''):
    if goal in {'interaction','answer-scroll','operation'} and selection=='interaction-recording':return 1
    return PRIORITIES.get(selection,99)
def hints(candidates,source_url):
    return [dict(c,selectionType=kind(c,source_url),priority=rank(kind(c,source_url)),
        nextAction='Acquire the observed original file; inspect its actual content.' if c.get('kind') in {'video','animated-image'} else
        'Inspect real controls and record the named operation if this claim describes interaction.' if c.get('kind')=='player-or-interactive' else
        'Inspect the actual full image/statement; translate meaningful English text.') for c in candidates]
def check_choice(review,discovered,prefix):
    selected=review.get('selectionType');errors=[]
    if selected not in KINDS:return [prefix+'record selectionType in the existing sourceMediaReview: '+', '.join(KINDS)+'. See references/evidence-selection-priority.md; no extra approval.']
    if selected=='interaction-recording' and review.get('choice')!='interaction-recording':errors.append(prefix+'a real interaction must use an actual recording, not a static page or decorative cursor.')
    goal=review.get('viewerGoal','')
    higher=[c for c in discovered if c.get('relevance')=='direct' and c.get('availability','available')=='available' and rank(c.get('selectionType'),goal)<rank(selected,goal)]
    if higher and not (review.get('whyNotHigherPriority') or review.get('whyNotMotion')):
        errors.append(prefix+'a reviewed, relevant higher-priority source is available. Use it or record the concrete readability/content/access reason in this same review.')
    return errors
