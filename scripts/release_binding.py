"""Current-artifact binding shared by final QA and packaging."""
import hashlib
from pathlib import Path

from cover_layout import cover_deliverables, episode_publish_only, publish_only, read_cover


def audio_sync_path(episode, video, *, publish=None):
    publish = episode_publish_only(episode) if publish is None else publish
    return episode/'qa'/f'{video.name}.audio-sync.json' if publish else Path(str(video)+'.audio-sync.json')


def final_bindings(episode):
    compact=episode.name.replace('-','')
    video=episode/'output'/f'final-ai-topic-{compact}.mp4'
    paths=[video,episode/'script/content.py',episode/'qa/visual_review.json']
    cover=read_cover(episode)
    sync_receipt=audio_sync_path(episode, video, publish=publish_only(cover))
    if sync_receipt.is_file(): paths.append(sync_receipt)
    paths.extend(value[0] for value in cover_deliverables(episode, cover).values())
    for directory in ('public','data'):
        paths.extend(p for p in (episode/directory).rglob('*') if p.is_file())
    result={}
    for path in sorted(set(paths)):
        value=None
        if path.is_file():
            digest=hashlib.sha256()
            with path.open('rb') as stream:
                for block in iter(lambda:stream.read(1024*1024),b''): digest.update(block)
            value=digest.hexdigest()
        result[path.relative_to(episode).as_posix()]=value
    return result
