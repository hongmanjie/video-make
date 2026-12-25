"""Shared interval arithmetic: an insert never exempts the silence beside it."""


def merged_windows(windows):
    result = []
    for start, end in sorted(windows):
        if end <= start:
            continue
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(end, result[-1][1]))
        else:
            result.append((start, end))
    return result


def subtract_windows(start, end, windows):
    remaining = [(start, end)]
    for left, right in merged_windows(windows):
        pieces = []
        for a, b in remaining:
            if right <= a or left >= b:
                pieces.append((a, b))
            else:
                if a < left:
                    pieces.append((a, left))
                if right < b:
                    pieces.append((right, b))
        remaining = pieces
    return remaining


def split_silences(silences, windows):
    outside, inside = [], []
    for item in silences:
        start, end = int(item['startMs']), int(item['endMs'])
        pieces = subtract_windows(start, end, windows)
        outside.extend(dict(item, startMs=a, endMs=b, unexcusedMs=b-a) for a, b in pieces)
        covered = end-start-sum(b-a for a, b in pieces)
        if covered:
            inside.append(dict(item, exemptMs=covered))
    return outside, inside
