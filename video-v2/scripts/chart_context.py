"""Keep the real axes and comparison frame visible in quantitative evidence."""
import json
from pathlib import Path

from source_focus import retained_view

AXIS_KEYS = {'xAxis', 'yAxis', 'plot'}
TABLE_KEYS = {'headers', 'comparison'}
RECT_KEYS = ('x', 'y', 'width', 'height')


def kind(media):
    for value in (media.get('contentKind'), (media.get('readability') or {}).get('mode')):
        if value in ('chart', 'table'):
            return value
    return None


def enabled(episode):
    marker = Path(episode) / 'data/account_motion_policy.json'
    return marker.is_file() and json.loads(marker.read_text(encoding='utf-8-sig')).get('chartContextVersion') == 1


def errors(media, public, name):
    data_kind = kind(media)
    if data_kind is None or media.get('kind', 'image') != 'image':
        return []
    errors = []
    if media.get('fit', 'contain') != 'contain' or any(media.get(key) for key in ('camera', 'scroll', 'textSelection')):
        errors.append(f'{name}: use a sharp contain frame for chart or table evidence and mark targets within it.')
    if not media.get('cropLineage'):
        if (media.get('evidenceView') or {}).get('mode') == 'detail':
            errors.append(f'{name}: a chart detail must link its retained original crop or use the full chart asset.')
        return errors
    regions = media.get('chartContext')
    required = AXIS_KEYS if data_kind == 'chart' else TABLE_KEYS
    if not isinstance(regions, dict) or not required.issubset(regions):
        return errors + [f'{name}: retain the whole chart or measure {", ".join(sorted(required))} in the original pixels; include any relevant legend and units.']
    try:
        view = retained_view(media, public)
        if not view:
            raise ValueError('provide exact crop lineage from the retained source')
        x, y, width, height = (view['bounds'][key] for key in RECT_KEYS)
        for key, region in regions.items():
            values = [region.get(field) for field in RECT_KEYS] if isinstance(region, dict) else []
            if len(values) != 4 or not all(type(value) is int for value in values):
                raise ValueError(f'{key} needs integer source-pixel x/y/width/height')
            rx, ry, rw, rh = values
            if min(rw, rh) <= 0 or rx < x or ry < y or rx + rw > x + width or ry + rh > y + height:
                raise ValueError(f'the crop clips {key}; widen the crop or use the full asset')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f'{name}: {exc}.')
    return errors
