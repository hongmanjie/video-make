"""Original and catalogued sound accents on the render mix only."""
import hashlib
import json
import math
from pathlib import Path
import wave

import numpy as np

LENGTH_MS = {'tap': 85, 'pop': 140, 'sweep': 185, 'hit': 155,
             'switch': 90, 'tick': 115, 'whoosh': 195, 'ui-click': 64,
             'page-flick': 145, 'data-pop': 135, 'confirm': 220,
             'soft-impact': 175, 'roll-in': 220}

CATALOG = Path(__file__).resolve().parents[1] / 'references/sounds/editorial/catalog.json'
USER_CATALOG = CATALOG.with_name('user-catalog.json')
REFERENCE_CATALOG = CATALOG.with_name('reference-catalog.json')
EDITORIAL_CATALOG = CATALOG.with_name('action-catalog.json')
CATALOG_RATE = 48_000
catalog_data = {path: json.loads(path.read_text(encoding='utf-8'))
                for path in (CATALOG, USER_CATALOG, REFERENCE_CATALOG, EDITORIAL_CATALOG)}
ACTION_SOUNDS = catalog_data[USER_CATALOG]['bindings']
REFERENCE_ACTION_SOUNDS = catalog_data[REFERENCE_CATALOG]['bindings']
EDITORIAL_SOUNDS = catalog_data[EDITORIAL_CATALOG]['bindings']
CATALOG_SOUNDS = {key: row for data in catalog_data.values() for key, row in data['sounds'].items()}
EDITORIAL_OPENING_ASSET = f'references/sounds/editorial/{CATALOG_SOUNDS[EDITORIAL_SOUNDS["opening-click"]]["file"]}'
catalog_by_sound = {key: path for path, data in catalog_data.items() for key in data['sounds']}
LENGTH_MS.update({key: math.ceil(row['samples'] * 1000 / CATALOG_RATE)
                  for key, row in CATALOG_SOUNDS.items()})


def asset_files(presets):
    chosen = set(presets).intersection(CATALOG_SOUNDS)
    catalogs = {catalog_by_sound[key] for key in chosen}
    return [*sorted(catalogs), *(CATALOG.parent / CATALOG_SOUNDS[key]['file'] for key in sorted(chosen))]


def sound_events(beats):
    events = []
    for beat in beats:
        if beat.get('sound'):
            events.append({'id': beat['id'], 'sound': beat['sound'], 'frame': beat.get('revealFrame', beat['startFrame'])})
        for i, item in enumerate(beat.get('labels') or [], 1):
            if item.get('sound'):
                events.append({'id': f'{beat["id"]}:{i}', 'sound': item['sound'], 'frame': item['frame']})
    return sorted(events, key=lambda item: item['frame'])


def _wave(preset, rate):
    if preset in CATALOG_SOUNDS:
        row = CATALOG_SOUNDS[preset]
        asset = CATALOG.parent / row['file']
        if not asset.resolve().is_relative_to(CATALOG.parent) or hashlib.sha256(asset.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError(f'{preset}: catalog asset is outside its folder or no longer matches its hash.')
        channels = row.get('channels', 1)
        with wave.open(str(asset), 'rb') as stream:
            if channels not in (1, 2) or (stream.getnchannels(), stream.getsampwidth(), stream.getframerate(), stream.getnframes()) != (channels, 2, rate, row['samples']):
                raise ValueError(f'{preset}: catalog asset must be PCM-16 at {rate} Hz with the declared channels and length.')
            pcm = np.frombuffer(stream.readframes(row['samples']), dtype='<i2') / 32768.0
            return pcm if channels == 1 else pcm.reshape(-1, channels)
    t = np.arange(round(rate * LENGTH_MS[preset] / 1000)) / rate
    tail = np.clip((t[-1] - t) / .012, 0, 1)
    attack = np.clip(t / .005, 0, 1)
    if preset == 'tap':
        body = (np.sin(2 * np.pi * 720 * t) + .27 * np.sin(2 * np.pi * 1540 * t)) * np.exp(-t / .018)
    elif preset == 'pop':
        phase = 2 * np.pi * (490 * t + 1700 * t**2)
        body = (np.sin(phase) + .23 * np.sin(2 * phase)) * np.exp(-t / .038)
    elif preset == 'hit':
        phase = 2 * np.pi * (290 * t - 530 * t**2)
        body = (np.sin(phase) + .32 * np.sin(2 * phase) + .16 * np.sin(3 * phase)) * np.exp(-t / .046)
    elif preset == 'switch':
        phase = 2 * np.pi * (930 * t - 2900 * t**2)
        grit = np.random.default_rng(15).normal(size=len(t))
        body = (np.sin(phase) + .26 * grit) * np.exp(-t / .016)
    elif preset == 'tick':
        body = np.zeros_like(t)
        for delay, frequency, gain in ((0, 1350, 1), (.044, 990, .56)):
            u = t - delay
            mask = u >= 0
            v = u[mask]
            body[mask] += gain * np.sin(2 * np.pi * frequency * v) * np.exp(-v / .011) * np.minimum(v / .003, 1)
    elif preset == 'whoosh':
        noise = np.random.default_rng(74).normal(size=len(t))
        bright = np.convolve(noise, np.ones(12)/12, 'same') - np.convolve(noise, np.ones(53)/53, 'same')
        body = bright * np.sin(np.pi * (t / t[-1])**.55)**1.6
    elif preset == 'ui-click':
        body = (np.sin(2*np.pi*1680*t) + .4*np.sin(2*np.pi*2360*t)) * np.exp(-t/.008)
    elif preset == 'page-flick':
        grit = np.random.default_rng(110).normal(size=len(t))
        grain = np.convolve(grit, np.ones(7)/7, 'same') - np.convolve(grit, np.ones(30)/30, 'same')
        body = grain * (np.exp(-((t-.025)/.018)**2) + .55*np.exp(-((t-.068)/.029)**2))
    elif preset == 'data-pop':
        body = (np.sin(2*np.pi*(500*t+950*t**2)) + .28*np.sin(2*np.pi*1080*t)) * np.exp(-t/.027)
    elif preset == 'confirm':
        body = np.zeros_like(t)
        for delay, frequency, level in ((0, 698.46, .7), (.059, 1046.50, 1)):
            v = t[t >= delay]-delay
            body[t >= delay] += level*np.sin(2*np.pi*frequency*v)*np.exp(-v/.043)*np.minimum(v/.009, 1)
    elif preset == 'soft-impact':
        body = (np.sin(2*np.pi*(238*t-405*t**2))+.22*np.sin(2*np.pi*510*t))*np.exp(-t/.038)
    elif preset == 'roll-in':
        body = np.sin(2*np.pi*(173*t+1120*t**2)) * np.sin(np.pi*t/t[-1])**2
    else:
        rng = np.random.default_rng(52)
        noise = rng.normal(size=len(t))
        smooth = lambda n: np.convolve(noise, np.ones(n) / n, 'same')
        body = (smooth(17) - smooth(71)) * np.sin(np.pi * t / t[-1])**2
    return body * attack * tail


def mix(pcm, events, *, fps, rate, voice_rms, ceiling, opening_samples, ratio=.34, peak=.13):
    facts = []
    previous_end = opening_samples
    for event in events:
        start = round(event['frame'] * rate / fps)
        wave = _wave(event['sound'], rate)
        end = start + len(wave)
        if start < previous_end or end > len(pcm):
            raise ValueError(f'{event["id"]}: sound overlaps the opening click, another accent or the end of the track.')
        previous_end = end
        gain = min(ratio * voice_rms / np.sqrt(np.mean(wave**2)), peak / np.max(np.abs(wave)))
        segment = pcm[start:end]
        track = wave[:, None] if wave.ndim == 1 else wave
        accent = np.clip(track * gain, -ceiling - segment, ceiling - segment)
        segment += accent
        fact = {**event, 'startSample': start, 'sampleCount': len(wave),
                'mixedPeak': float(np.max(np.abs(accent)))}
        if event['sound'] in CATALOG_SOUNDS:
            row = CATALOG_SOUNDS[event['sound']]
            fact.update(license=row['license'], assetSha256=row['sha256'])
            fact.update({key: row[key] for key in ('sourcePage', 'sourceFile', 'sourceSha256', 'sourceRangeSec') if key in row})
        facts.append(fact)
    return facts
