"""Match an observed source event frame to a real narration anchor; keep narration intact."""
import copy,math


def resolve_program(timeline):
    from attachment_reveal import playback_leads
    from text_selection import frame_at

    fps = timeline['fps']
    leads = playback_leads(timeline)
    for shot in timeline.get('visualShots', []):
        media = shot.get('media') or {}
        sync = media.get('videoSync')
        if not sync or shot.get('sourceInsertId'):
            continue
        anchor = sync['resolvedNarrationMs']
        anchor += sum(item['durationMs'] for item in timeline.get('sourceInserts', [])
                      if item['cutNarrationMs'] <= anchor)
        lead = leads.get(shot['id'], 0)
        start = (frame_at(shot['startMs'],fps)+lead)*1000/fps if lead else shot['startMs']
        if lead and anchor < start:
            raise ValueError(f"{shot['id']}: let the thumbnail pull back and open before the narration anchor {sync['anchorText']!r} so the source event can play on that word.")
        media.update(resolve(media,start,shot['endMs'],anchor))

def resolve(media,shot_start_ms,shot_end_ms,anchor_ms):
    plan=media.get('videoSync')
    if not plan:return media
    if media.get('kind')!='video' or not plan.get('anchorText'):raise ValueError('videoSync requires a video and actual narration anchorText')
    event=plan.get('sourceTimeMs');rate=media.get('playbackRate',1)
    if not all(type(x) in (int,float) and math.isfinite(x) for x in (event,rate,anchor_ms)) or event<0 or rate<=0:raise ValueError('Use the observed source event time and positive playbackRate')
    if not shot_start_ms<=anchor_ms<shot_end_ms:raise ValueError('The narration event is outside this shot; move its visual entry')
    start=event-(anchor_ms-shot_start_ms)*rate
    end=start+(shot_end_ms-shot_start_ms)*rate
    if start<0:raise ValueError('Video has insufficient pre-roll for this anchor; enter later or select an earlier source interval')
    if media.get('sourceDurationMs') is not None and end>media['sourceDurationMs']+1:raise ValueError('Video is too short for this aligned interval; select another interval instead of freezing/looping')
    # Keep real source tail padding for frame rounding / the next shot's dissolve.
    # The Sequence owns the end time; trimEnd must not cut off a final video frame.
    source_end=media.get('sourceDurationMs',end)
    padded_end=min(source_end,end+max(400,400*rate))
    result=copy.deepcopy(media);result.update(trimStartMs=round(start,3),trimEndMs=round(padded_end,3),loop=False,transition='cut')
    result['videoSync'].update(resolvedNarrationMs=round(anchor_ms,3),matchedFrameMs=event,method='observed-source-frame-to-real-speech-anchor')
    return result
