"""Arrange a new daily episode without touching narration or historical authoring."""
from copy import deepcopy

VERSION = 2

def current_policy(content):
    return content.get('VIDEO_LAYOUT_PROFILE') == 'landscape-daily-v1' and int(content.get('DAILY_PRESENTATION_POLICY_VERSION',0)) >= VERSION

def real_wide_media(media):
    if not isinstance(media,dict) or not media.get('asset'):
        return False
    if media.get('contentKind') in {'chart','table'}:
        return (media.get('completenessReview') or {}).get('status') == 'passed'
    return media.get('purpose') == 'evidence' and all(isinstance(media.get(key),(int,float)) for key in ('trimStartMs','trimEndMs')) and media['trimEndMs'] > media['trimStartMs']

def normalize_cues(cues, content):
    result=deepcopy(cues)
    if not current_policy(content):
        return result
    for cue in result:
        if not isinstance(cue,dict):
            continue
        # The whole cue has one stable geometry. A final table does not turn
        # preceding plain-text sub-visuals into a full-width evidence scene.
        visuals=cue.get('visuals') or []
        media=[item.get('media') for item in visuals] if visuals else [cue.get('videoMedia') or cue.get('evidence')]
        reason=str(cue.get('visualLayoutReason','')).strip()
        wide=cue.get('visualLayout') == 'evidence-wide' and bool(reason) and bool(media) and all(real_wide_media(item) for item in media)
        layout='evidence-wide' if wide else 'split'
        cue['visualLayout']=layout
        evidence=cue.get('evidence')
        if isinstance(evidence,dict):
            evidence['layoutProfile']='landscape-daily-v1';evidence['visualLayout']=layout
        for visual in visuals:
            value=visual.get('media')
            if isinstance(value,dict) and not ('trimStartMs' in value):
                value['layoutProfile']='landscape-daily-v1';value['visualLayout']=layout
    return result

def policy_record(before, after, content):
    if not current_policy(content):
        return None
    return {'version':VERSION,'overview':'actual-chapter-cues','defaultLayout':'summary-left-evidence-right',
            'layoutCorrections':[{'cueId':original.get('id'),'from':original.get('visualLayout'),'to':current.get('visualLayout'),
                'reason':'Wide layout needs an explicit reason and a complete chart/table or real demonstration; ordinary evidence uses the right slot.'}
                for original,current in zip(before,after) if original.get('visualLayout','split') != current.get('visualLayout','split')]}
