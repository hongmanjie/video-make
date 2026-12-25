"""Presentation of a complete source image; opt-in pan keeps original pixels."""
from __future__ import annotations


def display_scale(evidence: dict, width: int, height: int) -> float:
    scroll = None if evidence.get('contentKind') in {'chart', 'table'} else evidence.get('scroll')
    if isinstance(scroll, dict):
        return width / evidence['imageWidth'] * float(scroll.get('zoom', 1))
    return min(width / evidence['imageWidth'], height / evidence['imageHeight'])


def position(evidence: dict, width: int, height: int, progress: float) -> tuple[float, float]:
    scale = display_scale(evidence, width, height)
    iw, ih = evidence['imageWidth'] * scale, evidence['imageHeight'] * scale
    scroll = None if evidence.get('contentKind') in {'chart', 'table'} else evidence.get('scroll')
    if not isinstance(scroll, dict):
        return (width-iw)/2, (height-ih)/2
    path = scroll.get('path')
    if path:
        a, b = path[0], path[-1]
        for left, right in zip(path, path[1:]):
            if left['t'] <= progress <= right['t']:
                a, b = left, right
                break
        f = max(0, min(1, (progress-a['t'])/max(1e-9,b['t']-a['t'])))
        x, y = (a[k]+(b[k]-a[k])*f for k in ('x','y'))
    else:
        x, y = 0, scroll['from']+(scroll['to']-scroll['from'])*progress
    return -max(0,iw-width)*x, -max(0,ih-height)*y
