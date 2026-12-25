"""Fish teaching narration. The 888 client and take selection are shared with video-v2."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SHARED=ROOT.parent/'video-v2'
SPEED=1.15
ROUTE='fish-teaching-115'


# Canonical English spoken forms for abbreviations that TTS models often misread
# letter-by-letter or with dropped vowels. Applied ONLY to fishText (never screen captions).
SPOKEN_ENGLISH=(
    (re.compile(r'\bNginx\b',re.IGNORECASE),'Engine X'),
    (re.compile(r'\bepoll\b',re.IGNORECASE),'E poll'),
    (re.compile(r'\bC10K\b',re.IGNORECASE),'C ten K'),
    (re.compile(r'/api\b',re.IGNORECASE),'API'),
)


def _spoken_for_fish(text):
    out=text
    for pat,repl in SPOKEN_ENGLISH:
        out=pat.sub(repl,out)
    return out


def plan(lesson, *, local=False):
    # A scene change or subtitle wrap is not a speech reset.
    label=lesson.get('fishDirection','像跟朋友讲清一件有趣的事')
    if not local and not re.fullmatch(r'[\u3400-\u9fff，、]{4,20}',label):
        raise ValueError('Use one short Chinese direction for the whole lesson')
    beats=lesson['narration']
    breaks=set(lesson.get('voiceChunking',{}).get('breakBeforeBeatIds',[]))
    if breaks-{b['id'] for b in beats}:raise ValueError('Unknown voice boundary')
    groups=[]
    start=0
    while start<len(beats):
        length=0
        choices=[]
        for i in range(start,len(beats)):
            if i>start and beats[i]['id'] in breaks:break
            length+=len(beats[i]['text'])
            if length>305:break
            if (i+1==len(beats) or beats[i+1]['id'] in breaks or
                    re.search(r'[。？！!?][”’」』）)]?$',beats[i]['text'])):
                tail=sum(len(b['text']) for b in beats[i+1:])
                score=abs(225-length)+(150 if 0<tail<65 else 0)
                choices.append((score,i+1))
        if not choices:
            raise ValueError('No sentence break within 305 characters. Set breakBeforeBeatIds at a clause.')
        end=min(choices)[1]
        if local:
            import explainer_voice
            display=''.join(b['text'] for b in beats[start:end])
            groups.append(dict(chunkId=f'tts-{len(groups)+1:02d}',sentenceIndexes=list(range(start,end)),
                               displayText=display,text=explainer_voice.spoken(display),
                               chapters=list(dict.fromkeys(b['visualAnchor'] for b in beats[start:end]))))
            start=end
            continue
        parts=[]
        for b in beats[start:end]:
            cue=b.get('fishCue')
            if cue:
                if not isinstance(cue,str) or not re.fullmatch(r'[\u3400-\u9fff，、]{2,14}',cue):
                    raise ValueError('Invalid fishCue on '+b['id'])
                parts.append(f'[{cue}] '+_spoken_for_fish(b['text']))
            else:
                parts.append(_spoken_for_fish(b['text']))
        text=''.join(b['text'] for b in beats[start:end])
        spoken=''.join(parts)
        groups.append(dict(chunkId=f'tts-{len(groups)+1:02d}',sentenceIndexes=list(range(start,end)),
                           text=text,fishText=f'[{label}] '+spoken))
        start=end
    if local:return groups
    retries=lesson.get('fishRetakes',{})
    if not isinstance(retries,dict) or set(retries)-{c['chunkId'] for c in groups} or any(type(n)!=int or n<1 for n in retries.values()):
        raise ValueError('fishRetakes must map current chunk IDs to positive integers')
    for c in groups:
        if c['chunkId'] in retries:c['retake']='requested-'+str(retries[c['chunkId']])
    return groups


def shared():
    location=str(SHARED/'scripts')
    if location in sys.path:sys.path.remove(location)
    sys.path.insert(0,location)
    from fish_gateway import FishGateway,GatewayUnavailable
    from routed_audio import stored_credential
    from fish_selection import select
    return FishGateway,GatewayUnavailable,stored_credential,select


def run(ep,lesson,profile,runtime,write,sha):
    chunks=plan(lesson)
    if profile['voiceId'] not in ('warm-bestie-local-icl','minimax-explainer-fish-icl','minimax-explainer-v2-fish-icl'):
        raise ValueError('Fish teaching uses the selected Warm Bestie or MiniMax Explainer profile only')
    speed=float(lesson.get('fishSpeed',profile.get('gatewaySpeed',SPEED)))
    base=Path(profile['assetRoot'])
    def asset(name):
        item=profile['assets'][name]
        path=(base/item['path']).resolve()
        path.relative_to(base.resolve())
        data=path.read_bytes() if name=='reference' else path.read_text(encoding='utf8').strip().encode()
        if hashlib.sha256(data).hexdigest()!=item['sha256']:
            raise ValueError('Changed Fish '+name)
        return path
    ref,transcript=asset('reference'),asset('transcript')
    cfg=json.loads((SHARED/'runtime.paths.json').read_text('utf-8-sig'))
    Fish,Unavailable,credential,select=shared()
    write(ep/'input/fish-plan.json',dict(speed=speed,route=ROUTE,chunks=chunks))
    try:
        client=Fish(cfg,ref,transcript,token=credential(cfg),log_path=ep/'qa/fish-gateway.jsonl')
        takes=select(ep,client,ref,chunks,speed)
    except Unavailable as error:
        return str(error) or 'Gateway unavailable'
    # Preserve the selected WAVs. Match speech levels by constant gain only.
    import statistics
    center=statistics.median(t['metrics']['speechDb'] for t in takes)
    folder=ep/'input/fish-selected'
    folder.mkdir(exist_ok=True,parents=True)
    ff=runtime['ffmpegExecutable']
    entries=[]
    for take in takes:
        gain=max(-3,min(3,center-take['metrics']['speechDb']))
        file=folder/(take['chunk']['chunkId']+'.wav')
        subprocess.run([ff,'-loglevel','error','-y','-i',take['path'],'-af',f'volume={gain}dB',
                        '-c:a','pcm_f32le',file],check=True)
        entries.append(dict(file=file.name,sha256=sha(take['path']),gainDb=gain,
                            invocation=take['meta'].get('invocation'),take=take['number']))
    listing=folder/'selected.txt'
    listing.write_text(''.join("file '"+e['file']+"'\n" for e in entries),'utf8')
    audio=ep/'public/voiceover/final_voice.mp3'
    audio.parent.mkdir(exist_ok=True,parents=True)
    temp=audio.with_suffix('.pending.mp3')
    subprocess.run([ff,'-loglevel','error','-y','-f','concat','-safe','1','-i',listing,
        '-af','loudnorm=I=-16:TP=-1.5:LRA=9','-ar','44100','-c:a','libmp3lame','-q:a','2',temp],check=True)
    subprocess.run([ff,'-v','error','-xerror','-i',temp,'-f','null','-'],check=True)
    temp.replace(audio)
    write(ep/'data/voice-source.json',dict(engine='fish-drama-3-gateway',cloudSynthesis=True,
        referenceId=profile['voiceId'],referenceSha256=sha(ref),gatewaySpeed=speed,postprocessSpeed=1.,
        audioSha256=sha(audio),planSha256=sha(ep/'input/fish-plan.json'),chunks=entries))
    return None
