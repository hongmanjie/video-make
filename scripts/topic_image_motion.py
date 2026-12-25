"""Automatic picture replacement, separate from same-source reading/focus motion."""
from pathlib import Path
import hashlib,json,math
from attachment_reveal import adjacent_x_attachment, intake_pairs, planned as attachment_plan, source_asset
from media_stage import CONTINUOUS_PRESENTATION, EDITORIAL_PRESENTATION

ROOT=Path(__file__).resolve().parents[1]
CONFIG='references/topic-image-motion.json'
CURRENT_VERSION=2

def version(content,episode=None):
    configured=content.get('TOPIC_IMAGE_SWITCH_POLICY_VERSION',0)
    marker=episode/'data/account_motion_policy.json' if episode else None
    saved=json.loads(marker.read_text(encoding='utf-8-sig')).get('topicImageSwitchVersion',0) if marker and marker.is_file() else 0
    return max(configured, saved)

def enabled(content,episode=None):
    return version(content,episode)>=1

def config():return json.loads((ROOT/CONFIG).read_text(encoding='utf-8'))

def duration(shot,opening=False):
    c=config();length=shot['endMs']-shot['startMs']
    mode=(shot.get('media') or {}).get('imageSwitch')
    if not opening and mode=='cut':return 0
    limit={'quick':300, 'snap':180}.get(mode,c['switchDurationMs']) if not opening else c['openingDurationMs']
    value=min(limit,
              max(180,math.floor(length*c['openingMaxShotFraction' if opening else 'switchMaxShotFraction'])),
              math.floor(length*.5))
    return value if value>=120 else 0

def sha(public,asset):
    path=(public/asset).resolve();path.relative_to(public.resolve())
    return hashlib.sha256(path.read_bytes()).hexdigest()

def image_reentries(timeline, public):
    """Find a still or an exact-pixel derivative returning after a cutaway."""
    from source_focus import lineage
    limit = (math.inf if timeline.get('presentationVersion', 1) >= CONTINUOUS_PRESENTATION
             else config()['imageReentryWindowMs'])
    editorial = timeline.get('presentationVersion',1) >= EDITORIAL_PRESENTATION
    fps = timeline.get('fps',30)
    previous_family = None
    previous_end = None
    last, seen_assets, result = {}, {}, []
    for shot in timeline.get('visualShots') or []:
        media = shot.get('media') or {}
        if media.get('kind') != 'image' or not media.get('asset'):
            previous_family = None
            continue
        crop = lineage(media, public) or {}
        root_asset = crop.get('derivedFromAsset') or crop.get('sourceAsset') or media['asset']
        if root_asset not in seen_assets:
            seen_assets[root_asset] = sha(public, root_asset)
        family = seen_assets[root_asset]
        continuous = (family == previous_family and
                      (round(shot['startMs']*fps/1000) <= round(previous_end*fps/1000)
                       if editorial else shot['startMs'] <= previous_end))
        if family in last and not continuous:
            earlier = last[family]
            gap = shot['startMs'] - earlier['endMs']
            if 0 <= gap <= limit:
                row = {'asset': root_asset, 'earlierShotId': earlier['id'], 'returnShotId': shot['id'],
                       'atMs': shot['startMs'], 'gapMs': gap, 'reason': media.get('imageReentryReason')}
                if editorial:
                    row['anchor'] = media.get('imageReentryAnchor')
                result.append(row)
        last[family] = shot
        previous_family = family
        previous_end = shot['endMs']
    return result


def reentry_errors(timeline, public, sentences):
    """Require the editor's concrete callback and the real line that prompts it."""
    from media_stage import EDGE_TO_EDGE_PRESENTATION
    presentation = timeline.get('presentationVersion', 1)
    if presentation < EDITORIAL_PRESENTATION:
        return []
    from align_voiceover import normalized

    shots = {shot['id']: shot for shot in timeline.get('visualShots',[])}
    errors = []
    reentry_counts = {}
    for row in image_reentries(timeline,public):
        ident = row['returnShotId']
        asset = row['asset']
        reentry_counts[asset] = reentry_counts.get(asset, 0) + 1
        if presentation >= EDGE_TO_EDGE_PRESENTATION:
            if row['gapMs'] < 5000:
                errors.append(
                    f'{ident}: do not ping-pong back to the same image after a short '
                    f'({int(round(row["gapMs"]))}ms) cutaway; keep all highlights/zooms on '
                    'this image in one continuous passage.'
                )
                continue
            if reentry_counts[asset] > 1:
                errors.append(
                    f'{ident}: an evidence image may only be used once (at most one genuine '
                    'later callback is allowed when the narration explicitly calls back to it).'
                )
                continue
        index = shots[ident]['cueIndex']
        anchor = normalized(row['anchor']) if isinstance(row['anchor'],str) else ''
        reason = row['reason']
        if (not isinstance(reason,str) or not reason.strip() or not anchor or
                not 0 <= index < len(sentences) or normalized(sentences[index]).count(anchor) != 1):
            errors.append(f'{ident}: group the original image into one passage, or give imageReentryReason and quote the actual callback in this narration cue as imageReentryAnchor.')
    return errors


def review_reentries(timeline, reentries, sentences):
    """Show the two spoken lines so editorial review can judge the actual callback."""
    from align_voiceover import normalized

    shots = {shot['id']: shot for shot in timeline.get('visualShots', [])}
    generic_anchors = {
        '评论区聊聊', '在评论区聊聊', '评论区告诉我', '评论区见', '大家怎么看', '你怎么看',
        '你觉得呢', '欢迎留言', '点个关注', '意义非常直接', '说到这里', '接着往下看',
    }

    def narration(shot_id):
        index = shots[shot_id].get('cueIndex')
        return sentences[index] if isinstance(index, int) and 0 <= index < len(sentences) else None

    reviewed = []
    for entry in reentries:
        row = dict(entry, earlierNarration=narration(entry['earlierShotId']),
                   returnNarration=narration(entry['returnShotId']))
        anchor = row.get('anchor')
        if isinstance(anchor, str) and normalized(anchor) in generic_anchors:
            row['reviewHint'] = (
                f"「{anchor}」只能交代过渡或互动。核对回看的图是否对应这句真正重提的数据、原话或对象。"
                "只有互动或泛转场时，沿用上一镜或选与当下内容相关的画面。"
            )
        reviewed.append(row)
    return reviewed


def reading_entry_ms(shot, ms, fps):
    """End the incoming roll before a measured gesture, preserving a readable hold."""
    from text_selection import timing_factor
    media = shot['media']
    length = shot['endMs'] - shot['startMs']
    period = 1000 / fps
    available = length - 24 * period
    if moves := shot.get('readingMoves'):
        available = (moves[0]['startFrame'] - math.floor(shot['startMs']/period+.5) - 2)*period
    if plan := media.get('textSelection'):
        factor = timing_factor(plan, length)
        if plan['cameraDurationMs']:
            available = min(available, factor * plan['cameraStartMs'])
        elif plan['selections']:
            available = min(available, factor * plan['selections'][0]['startMs'] - 160)
    if marks := media.get('callouts'):
        available = min(available, min(m.get('startMs',0) for m in marks))
    scroll = media.get('scroll') or {}
    if scroll and not scroll.get('overviewMs') and scroll['from'] != scroll['to']:
        available = min(available,scroll.get('holdStartMs',0))
    # Only skip a roll if even a short entrance would obscure the next action.
    ms = min(ms, math.floor(available))
    return ms if ms >= 160 else 0


def planned(timeline,episode,focus):
    """Choose one transition for adjacent evidence, with source geometry first."""
    focus_ids={p['id'] for p in focus}
    rows=[];public=episode/'public'
    shots=timeline.get('visualShots') or []
    presentation = timeline.get('presentationVersion',1)
    refined = presentation >= 6
    editorial = presentation >= EDITORIAL_PRESENTATION
    pairs = intake_pairs(episode, shots, sha, retained=editorial) if refined else {}
    def pair_key(parent,target):
        still = source_asset(parent,public) if editorial and parent.get('kind') == 'image' else parent.get('asset')
        return still, target.get('asset')
    if presentation >= CONTINUOUS_PRESENTATION:
        # An intake receipt describes the connection. Only adjacent presentation uses it.
        adjacent = {pair_key(a.get('media') or {}, b.get('media') or {})
                    for a,b in zip(shots,shots[1:])}
        pairs = {key:value for key,value in pairs.items() if key in adjacent}
    opened = set()
    if shots and (shots[0].get('media') or {}).get('attachmentReveal') is not None:
        raise ValueError('The first shot cannot open an attachment from a preceding screenshot.')
    for previous,current in zip(shots,shots[1:]):
        pm,cm=previous.get('media') or {},current.get('media') or {}
        if (cm.get('attachmentReveal') and pm.get('asset')==cm.get('asset')
                and pm.get('attachmentReveal')==cm['attachmentReveal'] and current.get('readingMoves')
                and current['readingMoves'][0]['id'] != current['id']):
            continue  # This is a carried view of the same already-open attachment.
        pair = pair_key(pm,cm)
        intake = pairs.get(pair) if pair not in opened or cm.get('attachmentReveal') else None
        if cm.get('attachmentReveal') is not None or intake is not None:
            try:
                rows.append(attachment_plan(previous,current,public,timeline.get('fps',30),sha,
                                            refined=refined,intake=intake,presentation=max(6, presentation)))
            except (OSError, ValueError, TypeError, KeyError) as exc:
                raise ValueError(f'{current["id"]}: {exc}') from exc
            opened.add(pair)
            continue
        if refined and adjacent_x_attachment(pm, cm, editorial=editorial) and pair not in opened:
            raise ValueError(f'{current["id"]}: measure the same-post thumbnail and open the matching attachment from it.')
        directed = timeline.get('readingDirectorVersion') == 1
        if (not directed and (cm.get('readFocus') or cm.get('textSelection'))) or (
                pm.get('textSelection') and timeline.get('presentationVersion',1) < 5):
            continue
        if pm.get('kind')!='image' or cm.get('kind')!='image' or not pm.get('asset') or not cm.get('asset'):continue
        if pm['asset']==cm['asset'] or current['id'] in focus_ids:continue
        if abs(previous['endMs']-current['startMs'])>100:continue
        # Reading a different section of one long original is not a new page.
        if pm.get('cropLineage') or cm.get('cropLineage'):
            from source_focus import retained_view
            from scroll_reading import is_reading_pair
            parent,detail=retained_view(pm,public),retained_view(cm,public)
            if parent and detail and parent['sourceSha256']==detail['sourceSha256'] and (directed or is_reading_pair(pm,cm,parent,detail)):continue
        ms=duration(current)
        if directed and ms:
            ms = reading_entry_ms(current, ms, timeline.get('fps',30))
        scroll=cm.get('scroll') or {}
        if overview:=scroll.get('overviewMs'):
            if (timeline.get('imageSwitchPolicyVersion',CURRENT_VERSION)<2 or
                    not scroll.get('column') or timeline.get('presentationVersion',1)<5):
                continue
            # Bring in the full page first, then push and leave at least one
            # frame for the held viewport or move between reading stops.
            hold_end=scroll.get('holdEndMs',0) if scroll['from']!=scroll['to'] else 0
            available=current['endMs']-current['startMs']-overview-hold_end-1000/timeline.get('fps',30)
            ms=min(ms,math.floor(available))
            if ms<120:
                continue
        if not ms:continue
        preset = 'evidence-snap-v1' if cm.get('imageSwitch') == 'snap' else 'stack-cover-up-v1'
        if directed and preset == 'stack-cover-up-v1':
            preset = 'stack-roll-up-v2'
        rows.append({'id':current['id'],'previousId':previous['id'],'startMs':current['startMs'],
            'durationMs':ms,'preset':preset,'asset':cm['asset'],'previousAsset':pm['asset'],
            'assetSha256':sha(public,cm['asset']),'previousAssetSha256':sha(public,pm['asset'])})
    if missing := pairs.keys() - opened:
        parent, target = sorted(missing)[0]
        raise ValueError(f'Place the measured screenshot and its attachment next to each other at the matching narration: {parent} → {target}.')
    return rows

def phase_frames(timeline):
    fps=timeline.get('fps',30);result=set()
    for p in (timeline.get('accountMotionPolicy') or {}).get('imageTransitions',[]):
        start=round(p['startMs']*fps/1000)
        result.add(max(0,start-1))
        restore = (p.get('restore') or {}).get('durationMs',0)
        if restore:
            result.update(start+math.ceil(restore*t*fps/1000) for t in (.25,.5,.75,1))
        if restore or p.get('videoLeadFrames'):
            result.update(start+math.ceil((restore+p['durationMs']*t)*fps/1000) for t in (0,.25,.5,.75,1))
        else:
            result.update(round((p['startMs']+p['durationMs']*t)*fps/1000) for t in (0,.25,.5,.75,1))
    return result
