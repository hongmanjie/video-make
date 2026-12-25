"""Keep source clips visible for their complete aligned Remotion sequence."""
import math
from pathlib import Path


def dissolve_frames(incoming, outgoing):
    # Mirrors src/mediaEditing.ts; text stays a clean cut.
    if not incoming or not outgoing or not incoming.get('media') or not outgoing.get('media'):
        return 0
    a, b = incoming['media'], outgoing['media']
    if a.get('imageSwitch') or a.get('transition') != 'dissolve' or incoming['durationMs'] <= 500 or outgoing['durationMs'] <= 500:
        return 0
    if any(m.get('contentKind') in ('text', 'chart', 'table') or
           (m.get('readability') or {}).get('mode') == 'text' or m.get('callouts') for m in (a, b)):
        return 0
    return 0 if a.get('asset') == b.get('asset') or a.get('focusPush') else 6


def resume_source_video(timeline, *, verify=False):
    """Resume a named muted B-roll clip from the next unplayed 1x source frame."""
    from media_stage import CONTINUOUS_PRESENTATION
    from attachment_reveal import playback_leads

    shots = timeline.get('visualShots') or []
    fps = timeline.get('fps', 30)
    leads = playback_leads(timeline)
    frame = lambda ms: math.floor(ms * fps / 1000 + .5)
    by_id = {}
    last_request = None
    continue_adjacent = not verify and timeline.get('presentationVersion', 1) >= CONTINUOUS_PRESENTATION
    for i, shot in enumerate(shots):
        media = shot.get('media') or {}
        previous_id = media.get('resumeFrom')
        requested = (media.get('asset'), media.get('trimStartMs') or 0, media.get('trimEndMs'))
        if continue_adjacent and previous_id is None and i and requested == last_request and not leads.get(shot.get('id')):
            previous = shots[i-1]
            old = previous.get('media') or {}
            if (frame(previous['endMs']) == frame(shot['startMs']) and previous.get('id')
                    and not media.get('videoSync')
                    and not any(s.get('sourceInsertId') for s in (shot, previous))
                    and all(m.get('kind') == 'video' and not m.get('loop') and m.get('playbackRate', 1) == 1
                            and m.get('transition', 'cut') == 'cut' for m in (media, old))):
                end_ms = media.get('trimEndMs') or media.get('sourceDurationMs')
                following = shots[i+1] if i+1 < len(shots) else None
                required_end = (frame(old.get('trimStartMs') or 0) + frame(shot['endMs'])
                                - frame(previous['startMs']) - leads.get(previous['id'],0) + dissolve_frames(following, shot))
                if end_ms is not None and required_end <= frame(end_ms):
                    previous_id = previous['id']
                    media['resumeFrom'] = previous_id
                    media['trimStartMs'] = 0
        if previous_id is not None:
            label = f"{shot.get('id', i)} resumes {previous_id!r}"
            previous_index = by_id.get(previous_id) if isinstance(previous_id, str) else None
            if previous_index is None:
                raise ValueError(f'{label}: use a unique earlier shot ID.')
            previous = shots[previous_index]
            old = previous['media']
            if (any(p.get('kind') != 'video' or p.get('loop') or p.get('playbackRate', 1) != 1 or
                    p.get('transition', 'cut') != 'cut' for p in (media, old)) or
                    media['asset'] != old['asset'] or media.get('videoSync') or
                    shot.get('sourceInsertId') or previous.get('sourceInsertId') or
                    frame(previous['endMs']) > frame(shot['startMs']) or
                    dissolve_frames(shots[previous_index+1], previous)):
                raise ValueError(f'{label}: use the same muted video at 1x with clean cuts; no loop, new event anchor or independent original audio.')
            elapsed = frame(previous['endMs']) - frame(previous['startMs']) - leads.get(previous['id'],0)
            if elapsed < 1:
                raise ValueError(f'{label}: the earlier source must play at least one frame.')
            expected = frame(old.get('trimStartMs') or 0) + elapsed
            if verify:
                if 'trimStartMs' not in media or frame(media['trimStartMs']) != expected:
                    raise ValueError(f'{label}: resolved source trim changed; rebuild the timeline.')
            else:
                if media.get('trimStartMs') not in (None, 0) and frame(media['trimStartMs']) != expected:
                    raise ValueError(f'{label}: remove the competing manual trimStartMs; resumeFrom calculates the start.')
                media['trimStartMs'] = expected * 1000 / fps
        ident = shot.get('id')
        if ident:
            by_id[ident] = i if ident not in by_id else None
        last_request = requested


def validate_clip_coverage(timeline, source_duration, *, modern=True):
    """source_duration(asset) returns measured milliseconds, never narration estimates."""
    errors = []
    try:
        resume_source_video(timeline, verify=True)
    except (KeyError, ValueError, TypeError) as exc:
        errors.append('Source video continuity: ' + str(exc))
    fps = float(timeline.get('fps', 30))
    from attachment_reveal import playback_leads
    leads = playback_leads(timeline)
    shots = timeline.get('visualShots', [])
    for index, shot in enumerate(shots):
        media = shot.get('media') or {}
        if media.get('kind') != 'video':
            continue
        prefix = f"Visual shot {index} ({shot.get('id', '')})"
        try:
            actual_end = float(source_duration(media['asset']))
            start = float(media.get('trimStartMs') or 0)
            end = float(media['trimEndMs']) if media.get('trimEndMs') is not None else actual_end
            if not all(math.isfinite(v) for v in (actual_end, start, end)) or not 0 <= start < end <= actual_end + 1:
                errors.append(f'{prefix}: trim must lie inside the actual source video.'); continue
            if media.get('loop'):
                continue
            following = shots[index + 1] if index + 1 < len(shots) else None
            base = max(1, (math.floor(shot['endMs'] / 1000 * fps + .5) -
                           math.floor(shot['startMs'] / 1000 * fps + .5)) if modern else
                       math.ceil((shot['endMs'] - shot['startMs']) / 1000 * fps))
            if modern and following is None:
                hold=(timeline.get('followEnding') or {}).get('startMs')
                if hold is None and timeline.get('presentationVersion',1) >= 5:
                    hold = math.ceil(timeline.get('durationMs',shot['endMs'])/1000*fps)*1000/fps
                if isinstance(hold,(int,float)) and math.isfinite(hold):
                    last_end=max(math.floor(shot['endMs']/1000*fps+.5),min(math.ceil(shot['endMs']/1000*fps-1e-8),math.floor(hold/1000*fps+.5)))
                    base=max(1,last_end-math.floor(shot['startMs']/1000*fps+.5))
            fade = dissolve_frames(following, shot) if modern else (
                6 if following and base > fps / 2 and following['durationMs'] > 500 else 0)
            # Match JS Math.round used for trimBefore/trimAfter in CameraMedia.
            available = math.floor(end / 1000 * fps + .5) - math.floor(start / 1000 * fps + .5)
            speed=float(media.get('playbackRate',1))
            if not math.isfinite(speed) or speed<=0:raise ValueError('Video playbackRate must be positive')
            required = math.ceil((base + fade - leads.get(shot.get('id'),0))*speed)
            if required < 1:
                errors.append(f'{prefix}: leave playable footage after the attachment reveal.'); continue
            if available < required:
                errors.append(f'{prefix}: source trim has {available} frames but the aligned shot including dissolve needs {required}; extend/select a sufficient real clip before rendering.')
        except (KeyError, ValueError, TypeError, OSError) as exc:
            errors.append(f'{prefix}: cannot verify source clip timing: {exc}')
    return errors


def validate_episode_clip_coverage(episode, timeline, *, modern=True):
    from probe_media_quality import measure_media
    def duration(asset):
        path = (episode / 'public' / str(asset)).resolve()
        if not path.is_relative_to((episode / 'public').resolve()):
            raise ValueError('Video source must stay inside public.')
        return measure_media(path)['durationMs']
    return validate_clip_coverage(timeline, duration, modern=modern)
