"""Use the same canvas dimensions in Remotion, creation and final cover checks."""
from __future__ import annotations
import json
from pathlib import Path

LAYOUTS = json.loads((Path(__file__).resolve().parents[1] / 'src/cover-layouts.json').read_text(encoding='utf-8'))
LANDSCAPE_PROFILE = LAYOUTS['defaultLandscapeProfile']
PUBLISH_DELIVERY_PROFILE = LAYOUTS['publishDeliveryProfile']


def read_cover(episode: Path) -> dict:
    return json.loads((episode / 'public/cover-data.json').read_text(encoding='utf-8-sig'))


def publish_only(cover: dict) -> bool:
    return cover.get('deliveryProfile') == PUBLISH_DELIVERY_PROFILE


def episode_publish_only(episode: Path) -> bool:
    cover_path = episode / 'public/cover-data.json'
    return cover_path.is_file() and publish_only(read_cover(episode))


def landscape_cover_size(cover: dict) -> tuple[int, int]:
    profile = cover.get('landscapeProfile', 'legacy-1146x716')
    if profile not in LAYOUTS['landscapeProfiles']:
        raise ValueError(f'Unknown landscape cover profile: {profile!r}')
    size = LAYOUTS['landscapeProfiles'][profile]
    return size['width'], size['height']


def validate_cover_layout(cover: dict, episode_id: str) -> list[str]:
    if publish_only(cover):
        return []
    errors = []
    if episode_id[:10] >= LAYOUTS['requiredFromEpisodeDate'] and cover.get('landscapeProfile') != LANDSCAPE_PROFILE:
        errors.append('New hotspot covers must declare landscapeProfile=bilibili-16x9-v1 (1280x720); do not export the old 1146x716 canvas.')
    profile = cover.get('deliveryProfile')
    if profile is not None and profile != LAYOUTS['deliveryProfile']:
        errors.append(f'Unknown cover deliveryProfile: {profile!r}')
    if episode_id[:10] >= LAYOUTS['dualRequiredFromEpisodeDate'] and profile != LAYOUTS['deliveryProfile']:
        errors.append('Current covers must declare deliveryProfile=bilibili-dual-v1 and deliver native 4:3 plus 16:9 files; do not ask the user to crop.')
    try:
        landscape_cover_size(cover)
    except (ValueError, TypeError) as exc:
        errors.append(str(exc))
    return errors


def validate_cover_dimensions(cover: dict, size: tuple[int, int], portrait: bool = False) -> list[str]:
    expected = tuple(LAYOUTS['portrait'][key] for key in ('width', 'height')) if portrait else landscape_cover_size(cover)
    if size != expected:
        return [f'Cover is {size[0]}x{size[1]}, expected {expected[0]}x{expected[1]}; regenerate at the correct canvas size instead of asking the user to crop.']
    return []


def uses_bilibili_dual_cover(cover: dict) -> bool:
    return cover.get('deliveryProfile') == LAYOUTS['deliveryProfile']


def cover_deliverables(episode: Path, cover: dict | None = None) -> dict[str, tuple[Path, tuple[int, int]]]:
    cover = read_cover(episode) if cover is None else cover
    compact = episode.name.replace('-', '')
    result = {}
    if not publish_only(cover):
        result['landscape'] = (episode / f'output/cover-landscape-{compact}.png', landscape_cover_size(cover))
    result['portrait'] = (episode / f'output/cover-portrait-{compact}.png',
                          tuple(LAYOUTS['portrait'][k] for k in ('width', 'height')))
    if uses_bilibili_dual_cover(cover) or publish_only(cover):
        result['bilibili43'] = (episode / f'output/cover-bilibili-4x3-{compact}.png',
                              tuple(LAYOUTS['bilibili43'][k] for k in ('width', 'height')))
    return result


def validate_cover_outputs(episode: Path) -> tuple[list[str], dict]:
    """Read the actual PNG bytes, not only composition or filename metadata."""
    from PIL import Image
    import hashlib
    cover = read_cover(episode)
    errors = validate_cover_layout(cover, episode.name)
    artifacts = {}
    for kind, (path, expected) in cover_deliverables(episode, cover).items():
        if not path.is_file() or path.stat().st_size == 0:
            errors.append(f'Missing cover deliverable: {path.name}')
            continue
        try:
            with Image.open(path) as image:
                image.load()
                size = image.size
                if image.format != 'PNG':
                    errors.append(f'{path.name} must contain actual PNG image data.')
            if size != expected:
                errors.append(f'{path.name} is {size[0]}x{size[1]}, expected {expected[0]}x{expected[1]}; render the native layout, never stretch or crop a different cover.')
            artifacts[kind] = {'file':str(path),'width':size[0],'height':size[1], 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        except (OSError, ValueError) as exc:
            errors.append(f'Could not decode {path.name}: {exc}')
    return errors, {'deliveryProfile':cover.get('deliveryProfile','legacy'),'artifacts':artifacts}
