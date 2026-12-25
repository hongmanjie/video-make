"""Prepare current-media observations without claiming perception on behalf of the editor."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

from episode_paths import PROJECT_DIR, resolve_episode_dir

SCOPE = 'data/review_scope.json'
AUDIO = 'data/audio_listen_review.json'
VISUAL = 'qa/visual_review.json'
SEQUENCE = 'qa/final-sequence/receipt.json'
POLICY = 'episode-media-v1'
GUIDE = 'references/episode-review.md'
AUDIO_CHECKS = ('noOmissions', 'noInsertions', 'noRepetitions', 'noStutters',
                'namesAndNumbersCorrect', 'emotionNatural', 'voiceContinuous')


def scope(episode):
    return {'episodeId': episode.name, 'policy': POLICY}


def enabled(episode, content):
    return (episode/SCOPE).exists() or 'MEDIA_REVIEW_POLICY' in content


def read(path):
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError(f'{path.name} 应为 JSON 对象')
    return data


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2)
        fp.write('\n')
    os.replace(fp.name, path)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest().upper()


def check_scope(episode, content):
    if content.get('MEDIA_REVIEW_POLICY') != POLICY or read(episode/SCOPE) != scope(episode):
        raise ValueError('审查策略与完整期号不符，请恢复本期脚手架字段。')
    if content.get('FINAL_VISUAL_REVIEW_POLICY') != 'playback-or-sequence-v1':
        raise ValueError('请保留本期连续播放或完整序列审查策略。')


def blank_probe():
    return {'tool': '', 'result': 'pending', 'detail': '', 'limitation': ''}


def audio_path(episode, content):
    path = (episode/'public'/content.get('AUDIO_FILE', 'voiceover/final_voice.mp3')).resolve()
    path.relative_to((episode/'public').resolve())
    return path


def video_path(episode):
    return episode/'output'/('final-ai-topic-' + episode.name.replace('-', '') + '.mp4')


def audio_target(episode, content):
    audio = audio_path(episode, content)
    digest = sha(audio)
    coverage_path = episode/'data/alignment_coverage.json'
    coverage = read(coverage_path)
    analysis = read(episode/'data/audio_analysis.json')
    if (coverage.get('status') != 'passed' or coverage.get('audioSha256', '').upper() != digest
            or analysis.get('episodeDate') != episode.name):
        raise ValueError('复听范围与本期旁白不符，请先完成当前音频对齐。')
    duration = analysis['finalDurationMs']
    chunks = analysis['chunkBoundaries']
    if type(duration) != int or duration <= 0 or not isinstance(chunks, list) or not chunks:
        raise ValueError('缺少本期真实时长或接缝时间。')
    windows = [{'kind': 'opening', 'startMs': 0, 'endMs': min(6000, duration)}]
    for item in coverage.get('listenWindows', []):
        # ASR pads its suggested windows. A final word can extend past EOF.
        start = max(0, int(item.get('startMs', 0)))
        end = min(duration, int(item.get('endMs', duration)))
        if start >= end:
            raise ValueError('复听提示超出本期时长，请核对对齐。')
        windows.append({'kind': 'pronunciation', 'startMs': start, 'endMs': end,
                        'context': item['context'], 'expected': item.get('expected', ''),
                        'asr': item.get('heard', '')})
    for row in chunks[1:]:
        pos = row['startMs']
        if type(pos) != int or not 0 < pos < duration:
            raise ValueError('接缝不在本期音频范围内。')
        windows.append({'kind': 'join', 'chunkId': row['chunkId'],
                        'startMs': max(0, pos-3000), 'endMs': min(duration, pos+3000)})
    import fish_delivery
    if fish_delivery.applies(content):
        # Only the published takes can define these offsets, including after a partial retake.
        record = read(episode/'input/raw_voice_chunks/routed-generation.json')
        details = {r['chunkId']: r.get('delivery', {}) for r in record['chunks']}
        windows[0].update(compareWith=fish_delivery.SAMPLE,
                          referenceSha256=fish_delivery.ANCHOR_SHA,
                          focus='先听样本前五秒，再听本期开头。比较起伏、咬字力度和说话的兴致。')
        for row in chunks:
            start, end = row['startMs'], row['endMs']
            result = details.get(row['chunkId'], {})
            offset = result.get('weakestMs', (end - start) // 2 - 2500)
            pos = max(start, min(start + offset, end - 5000))
            if pos == 0 and end > 6000:
                pos = (end - 5000) // 2
            if min(pos + 5000, end) <= windows[0]['endMs']:
                continue
            windows.append({'kind':'delivery', 'chunkId':row['chunkId'], 'startMs':pos,
                            'endMs':min(pos + 5000, end), 'needsAttention':result.get('retry', True),
                            'focus':'对照开头和样本，检查是否越念越平、换声或过度用力。'})
        if duration > 6000 and not any(w['kind']=='delivery' and w['endMs']==duration for w in windows):
            windows.append({'kind':'delivery-end', 'startMs':max(0, duration-5000), 'endMs':duration,
                            'focus':'末段与开头对听，确认整期说话状态一致。'})
    return {'episodeId': episode.name, 'audioFile': audio.relative_to(episode.resolve()).as_posix(),
            'audioSha256': digest, 'durationMs': duration, 'coverageSha256': sha(coverage_path),
            'listenWindows': [{**w, 'observation': ''} for w in windows]}


def video_target(episode):
    video = video_path(episode)
    video.resolve().relative_to(episode.resolve())
    cue = read(episode/'public/cue.json')
    if cue.get('episodeDate') != episode.name:
        raise ValueError('时间线不属于本期。')
    ms = round(cue['durationMs'])
    if ms <= 0:
        raise ValueError('缺少成片时间线。')
    return {'episodeId': episode.name, 'reviewedVideo': {
        'file': video.relative_to(episode).as_posix(), 'sha256': sha(video), 'durationMs': ms}}


def filled(value):
    return isinstance(value, str) and value.strip().casefold() not in {
        '', '-', '...', '…', 'ok', 'true', 'passed', 'n/a', 'todo', 'pending', '正常', '通过', '无', '未听', '未看'}


def probe_errors(review, result):
    probe = review.get('probe')
    if not isinstance(probe, dict) or probe.get('result') != result:
        return [f'请单独核实本期文件的读取能力，登记 probe.result（{result}）。']
    if not filled(probe.get('tool')) or not filled(probe.get('detail')):
        return ['缺少本次实际输入工具及其返回情况。不能用其他期或客观报告推断当前能力。']
    if result == 'unavailable':
        if probe.get('limitation') not in ('no-input-tool', 'read-error', 'partial-input'):
            return ['记录 probe.limitation 和试读失败详情。可选 no-input-tool、read-error、partial-input。']
    elif probe.get('limitation'):
        return ['实际能读时请清空旧的能力限制。']
    return []


def audio_errors(review, target):
    errors = []
    if any(review.get(k) != v for k, v in target.items() if k != 'listenWindows'):
        errors.append('旁白期号、文件、哈希、时长或复听清单过期。')
    rows = review.get('listenWindows')
    if (not isinstance(rows, list) or len(rows) != len(target['listenWindows'])
            or any(not isinstance(row, dict) or {**row, 'observation': ''} != expected
                   for row, expected in zip(rows, target['listenWindows']))):
        return errors + ['开头、逐项 listenWindows 和接缝必须与本期完全匹配。']
    checks = review.get('checks')
    if not isinstance(checks, dict):
        return errors + ['缺少本期听审检查项。']
    if review.get('status') == 'not-performed':
        errors += probe_errors(review, 'unavailable')
        if not filled(review.get('notes')):
            errors.append('记录本次试读受限的具体情况和实际听到的范围。')
        if (review.get('fullListenCompleted') is not False or review.get('auditionReviewed') is not False
                or any(checks.get(k) is not False for k in AUDIO_CHECKS)
                or any(row.get('observation') for row in rows)):
            errors.append('未实听不能登记听审通过或听感。')
    elif review.get('status') == 'passed':
        errors += probe_errors(review, 'available')
        if (review.get('fullListenCompleted') is not True or review.get('auditionReviewed') is not True
                or not filled(review.get('listeningMethod')) or not filled(review.get('notes'))
                or review.get('reviewedBy') != 'production-ai'
                or any(checks.get(k) is not True for k in AUDIO_CHECKS)):
            errors.append('须实听本期完整旁白，记录方法、具体听感并逐项检查。')
        for i, row in enumerate(rows, 1):
            if not filled(row.get('observation')):
                errors.append(f'第 {i} 项 {row["startMs"]}–{row["endMs"]}ms 缺具体听感。')
    else:
        errors.append('本期旁白待实听或存在缺陷。客观检查不能替代能力核实。')
    return errors


def video_errors(review, target):
    if review.get('episodeId') != target['episodeId'] or review.get('reviewedVideo') != target['reviewedVideo']:
        return ['需重新核对本期 MP4 的期号、路径、哈希和时间线。']
    errors = []
    if review.get('status') != 'passed' or not filled(review.get('notes')):
        errors.append('需实看当前画面并写下构图和动态观察。')
    if review.get('reviewMode') == 'playback':
        errors += probe_errors(review, 'available')
        if review.get('fullWatchCompleted') is not True or review.get('playbackUnavailableReason'):
            errors.append('完整播放必须确认覆盖首尾，不能同时登记无法播放。')
    elif review.get('reviewMode') == 'frame-sequence':
        errors += probe_errors(review, 'unavailable')
        if (review.get('fullWatchCompleted') is not False or not filled(review.get('playbackUnavailableReason'))
                or review.get('sequenceReceipt') != SEQUENCE):
            errors.append('序列审看必须如实说明连续播放限制并使用本期序列。')
        if (review.get('sequencePerceptualViewing') != 'performed'
                or not filled(review.get('sequenceObservations')) or not review.get('reviewedSheets')
                or not review.get('sequenceReceiptSha256')):
            errors.append('序列审看需核对所有联系表，记录所见及本期抽帧回执。')
    else:
        errors.append('先尝试读取本期 MP4，再选 playback 或 frame-sequence。')
    rows = review.get('representativeFramesChecked')
    duration = target['reviewedVideo']['durationMs']
    if (not isinstance(rows, list) or not all(isinstance(r, dict) and type(r.get('atMs')) == int
            and 0 <= r['atMs'] < duration and filled(r.get('observation')) for r in rows)
            or {row['atMs']*3//duration for row in rows} != {0, 1, 2}):
        errors.append('成片前、中、后三段各记一处实际时间和所见。')
    return errors


def sheet_errors(episode, review, target):
    """Check the sheet list here. Final release additionally verifies the actual pixels."""
    path = episode/SEQUENCE
    if not path.is_file() or review.get('sequenceReceiptSha256') != sha(path):
        return ['本期抽帧回执缺失或已变化，请重新核对联系表。']
    receipt = read(path)
    if (receipt.get('videoSha256') != target['reviewedVideo']['sha256']
            or receipt.get('fullDecodeCompleted') is not True):
        return ['联系表未完整解码当前成片。']
    expected = [s['file'] for s in receipt['sheets']]
    viewed = review.get('reviewedSheets')
    if not expected or not isinstance(viewed, list) or sorted(viewed) != sorted(expected):
        return ['请实看并登记本期全部联系表，核对是否遗漏、重复或混入其他期。']
    return []


def review_status(episode, content):
    """Used by the read-only inventory and the final gate. Existing visual checks still apply."""
    if not enabled(episode, content):
        return {'policy': 'legacy', 'errors': []}
    result = {'policy': POLICY, 'errors': []}
    try:
        check_scope(episode, content)
    except (ValueError, OSError) as exc:
        result['errors'].append(str(exc))
        result['nextAction'] = f'先恢复 {episode.name} 的审查策略和 {SCOPE}，见 {GUIDE}。'
        return result
    for kind, path, validate in [('audio', AUDIO, audio_errors), ('video', VISUAL, video_errors)]:
        try:
            required = audio_path(episode, content) if kind == 'audio' else video_path(episode)
            if not required.is_file():
                result[kind] = 'waiting-for-media'
                result['errors'].append(f'{path}: 等待生成 {required.name}')
                continue
            target = audio_target(episode, content) if kind == 'audio' else video_target(episode)
            report = read(episode/path)
            errors = validate(report, target)
            if kind == 'audio':
                result['listenWindows'] = sum(r['kind'] == 'pronunciation' for r in target['listenWindows'])
            elif report.get('reviewMode') == 'frame-sequence' and not errors:
                errors += sheet_errors(episode, report, target)
            result[kind] = 'pending' if errors else (report['status'] if kind == 'audio' else report['reviewMode'])
        except (OSError, ValueError, AttributeError, TypeError, KeyError) as exc:
            result[kind] = 'pending'
            errors = [str(exc)]
        result['errors'].extend(f'{path}: {e}' for e in errors)
    if result['errors']:
        result['nextAction'] = f'pnpm review:prepare --date {episode.name}  ·  {GUIDE}'
    return result


def prepare(episode, content, kind):
    """Fill identities, timestamps and paths only. Never promote or rebind prior observations."""
    from create_episode import AUDIO_LISTEN_REVIEW, VISUAL_REVIEW
    check_scope(episode, content)
    is_audio = kind == 'audio'
    path = episode/(AUDIO if is_audio else VISUAL)
    target = audio_target(episode, content) if is_audio else video_target(episode)
    prior = read(path) if path.is_file() else {}
    if prior.get('episodeId', episode.name) != episode.name:
        raise ValueError(f'{path.name} 来自别期，请先恢复本期文件。')
    identity = ('audioSha256','coverageSha256','durationMs','audioFile') if is_audio else ('reviewedVideo',)
    same = all(prior.get(k) == target[k] for k in identity)
    if same and is_audio:
        same = [{**r, 'observation': ''} for r in prior.get('listenWindows', [])] == target['listenWindows']
    if same:
        draft = dict(prior)
    else:
        if prior.get('status') == 'failed':
            if not is_audio:
                if (prior.get('reviewedVideo') or {}).get('sha256') == target['reviewedVideo']['sha256']:
                    raise ValueError('当前视频仍有未解决的问题。')
            else:
                from audio_quality import reported_defect_errors
                if (not prior.get('audioSha256') or prior['audioSha256'].upper() == target['audioSha256']
                        or reported_defect_errors(episode, audio_path(episode, content))):
                    raise ValueError('当前音频或问题原段尚未修复，保留失败记录。')
        if prior and (prior.get('audioSha256') or prior.get('reviewedVideo') or prior.get('status') != 'needs_review'):
            archive = episode/'qa/review-history'/f'{kind}-{sha(path)}.json'
            if not archive.exists():
                save(archive, prior)
        draft = {**(AUDIO_LISTEN_REVIEW if is_audio else VISUAL_REVIEW), **target}
        if is_audio:
            analysis = read(episode/'data/audio_analysis.json')
            for key in ('voiceId', 'speed', 'modelSpeed', 'effectiveSpeed'):
                if analysis.get(key) is not None:
                    draft[key] = analysis[key]
                elif key == 'effectiveSpeed' and analysis.get('gatewaySpeed') is not None:
                    draft[key] = analysis['gatewaySpeed']
                elif key in prior:
                    draft[key] = prior[key]
        else:
            draft['representativeFramesChecked'] = [
                {'atMs': None, 'observation': ''} for _ in range(3)]
    media = target['audioFile'] if is_audio else target['reviewedVideo']['file']
    result = {'report': str(path), 'read': str(episode/media), 'status': draft['status']}
    if is_audio:
        result['listenWindows'] = draft['listenWindows']
        if draft['listenWindows'][0].get('compareWith'):
            result['deliveryReference'] = str(PROJECT_DIR/draft['listenWindows'][0]['compareWith'])
    elif (episode/SEQUENCE).is_file():
        receipt = read(episode/SEQUENCE)
        if receipt.get('videoSha256') == target['reviewedVideo']['sha256']:
            result['availableSheets'] = [s['file'] for s in receipt['sheets']]
            if draft['status'] == 'needs_review' and not draft.get('reviewedSheets'):
                draft.update(sequenceReceipt=SEQUENCE, sequenceReceiptSha256=sha(episode/SEQUENCE))
    if draft != prior:
        save(path, draft)
    return result


def clips(episode, content):
    """Extract optional focus windows and consecutive WAVs for tools with input limits."""
    target = audio_target(episode, content)
    ffmpeg = read(PROJECT_DIR/'runtime.paths.json')['ffmpegExecutable']
    folder = episode/'qa/listen-clips'/target['audioSha256']
    folder.mkdir(parents=True, exist_ok=True)
    def extract(name, start, end):
        dest = folder/f'{name}-{start}-{end}.wav'
        subprocess.run([ffmpeg, '-v','error','-nostdin','-y','-ss',str(start/1000),
                        '-i',str(episode/target['audioFile']),'-t',str((end-start)/1000),
                        '-vn','-c:a','pcm_s16le',str(dest)], check=True)
        return str(dest)
    focus = [extract(f'focus-{i:02d}', w['startMs'], w['endMs'])
             for i,w in enumerate(target['listenWindows'], 1)]
    duration = target['durationMs']
    full = [extract(f'part-{i:02d}', start, min(start + 15000, duration))
            for i,start in enumerate(range(0,duration,15000),1)]
    return {'fullTrack': full, 'focus': focus}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date', required=True)
    parser.add_argument('--clips', action='store_true', help='Extract local WAVs for the opening, prompts and joins.')
    parser.add_argument('--video-only', action='store_true')
    parser.add_argument('--check', action='store_true', help='Read-only check of this episode’s review records.')
    args = parser.parse_args()
    episode = resolve_episode_dir(None, args.date)
    from episode_content import load_namespace
    content = load_namespace(episode/'script/content.py')
    if not enabled(episode, content):
        print('历史期保留原回执与原规则。')
        return
    from workflow_integrity import require
    require(episode)
    if args.check:
        status = review_status(episode, content)
        print(json.dumps(status, ensure_ascii=False, indent=2))
        raise SystemExit(1 if status['errors'] else 0)
    result = {'episode': episode.name, 'guide': GUIDE,
              'action': '用当前会话媒体工具（如 read_file）分别读本期原声和成片，按实际返回填写。生成表格不代表听过或看过。'}
    if not args.video_only:
        result['audio'] = prepare(episode, content, 'audio')
        if args.clips:
            result['clips'] = clips(episode, content)
    if args.video_only or video_path(episode).is_file():
        result['video'] = prepare(episode, content, 'video')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
