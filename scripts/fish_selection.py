"""Score entire Fish takes and choose a continuous path. No time/pitch edits."""
from difflib import SequenceMatcher
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import fish_delivery
from fish_gateway import GatewayUnavailable, SETTINGS, clip_facts
from narration_pace import spoken_syllables, UNITS
from voiceover_pipeline import atomic_json, read_json

ROOT = Path(__file__).resolve().parents[1]
POLICY = 'fish-seams-1'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def cosine(a,b):
    return round(sum(x*y for x,y in zip(a,b)),6)


def st(a,b):
    return abs(12*math.log2(a/b)) if a and b else 0.


def transcript_score(text, asr):
    from align_voiceover import normalized
    ref,heard=normalized(text),normalized(asr)
    match=SequenceMatcher(None,ref,heard,autojunk=False)
    # A second long run of the very same words is different from a homophone.
    repeated=any(heard.count(s)>max(1,ref.count(s))
                 for i in range(len(heard)-11) if (s:=heard[i:i+12]) in ref)
    gaps=[j-i for op,i,j,a,b in match.get_opcodes() if op=='delete']
    return round(match.ratio(),4),repeated,max(gaps,default=0)


def inspect_takes(reference, paths, folder):
    # Cache local features by audio bytes; never read transcripts from a previous script.
    runtime=read_json(ROOT/'runtime.paths.json')
    folder.mkdir(parents=True,exist_ok=True)
    files=[reference,*paths]
    cache=[folder/(digest(p.read_bytes())+'.metrics.json') for p in files]
    pending=[i for i,c in enumerate(cache) if not c.is_file() or read_json(c).get('policy')!=POLICY]
    if pending:
        job=dict(model=runtime['speakerEvaluationModel'],files=[str(files[i].resolve()) for i in pending])
        raw=subprocess.check_output([runtime['speakerEvaluationPython'],'-B','-X','utf8',
                                     ROOT/'scripts/fish_acoustics.py'],input=json.dumps(job).encode())
        acoustic=json.loads(raw.decode().splitlines()[-1])
        need_asr=[i for i in pending if i]
        if need_asr:
            sys.path.insert(0,runtime['alignmentRuntime'])
            try:
                from faster_whisper import WhisperModel
                models=sorted(Path(runtime['whisperModelRoot']).glob('models--Systran--faster-whisper-small/snapshots/*/model.bin'))
                if not models:raise ValueError('Local Whisper small missing')
                asr=WhisperModel(str(models[-1].parent),device='cpu',compute_type='int8',cpu_threads=6)
                for i,m in zip(pending,acoustic,strict=True):
                    if i:
                        segs,_=asr.transcribe(str(files[i]),language='zh',initial_prompt='以下是简体中文。',
                                              beam_size=2,condition_on_previous_text=False)
                        m['asr']=''.join(s.text for s in segs)
            finally:
                sys.path.remove(runtime['alignmentRuntime'])
        for i,m in zip(pending,acoustic,strict=True):
            atomic_json(cache[i],dict(policy=POLICY,**m))
    ref,*measured=[read_json(c) for c in cache]
    for m in measured:
        m['referenceSimilarity']=cosine(m['embedding'],ref['embedding'])
    return measured


def score(take,target):
    m=take['metrics']
    text=take['chunk']['text']
    duration=take['meta']['durationSec']
    sps=spoken_syllables(text)/duration
    similarity,repeat,gap=transcript_score(text,m['asr'])
    issues=[]
    if repeat:issues.append('repeated phrase')
    if gap>=12:issues.append('possible omission')
    if similarity<.68:issues.append('poor ASR match')
    if m['silenceMs']>=1550:issues.append('long silence')
    if not 3<=len(UNITS.findall(text))/duration<=9:issues.append('abnormal pace')
    if m['referenceSimilarity']<.85:issues.append('weak speaker match')
    if m['pitch'] is None:issues.append('no measurable pitch')
    rise=st(m['onset'],m['pitch']) if (m['onset'] or 0)>(m['pitch'] or 0) else 0
    cost=(abs(sps/target-1)*9 + (1-similarity)*12 + max(0,rise-4)*.4
          + (1-m['referenceSimilarity'])*40 + max(0,m['silenceMs']-800)/350)
    take.update(cost=round(cost,4),rate=round(sps,3),issues=issues,match=similarity)


def seam(a,b):
    x,y=a['metrics'],b['metrics']
    style = 0.
    if a.get('delivery') and b.get('delivery'):
        left,right = a['delivery']['full'],b['delivery']['full']
        style = (.38 * abs(left['presenceDb'] - right['presenceDb'])
                 + .3 * abs(left['spanSt'] - right['spanSt']))
    return (style + abs(a['rate']/b['rate']-1)*9 + st(x['tail'],y['head'])*.48
            + st(x['pitch'],y['pitch'])*.42 + abs(x['speechDb']-y['speechDb'])*.12
            + (1-cosine(x['embedding'],y['embedding']))*38)


def best_path(groups):
    paths=[(0,[])]
    for group in groups:
        usable=[t for t in group if not t['issues']]
        if not usable:raise ValueError('No valid Fish take for '+group[0]['chunk']['chunkId'])
        paths=[min(((cost+t['cost']+(seam(path[-1],t) if path else 0),path+[t])
                    for cost,path in paths),key=lambda pair:pair[0]) for t in usable]
    return min(paths,key=lambda pair:pair[0])[1]


def select(episode,client,reference,chunks,speed,forced=(),nonce='',fixed=None,*,policy=POLICY):
    fixed=fixed or {}
    delivery = policy == fish_delivery.POLICY and 'deliveryAnchorSha256' in chunks[0]
    if delivery and any(c.get('deliveryAnchorSha256') != fish_delivery.ANCHOR_SHA for c in chunks):
        raise ValueError('Rebuild the Fish delivery manifest.')
    anchor = fish_delivery.anchor() if delivery else None
    report=episode/'qa/fish-selection.json'
    # Keep approved neighbours cached, but allow a failed group to recover on the next run.
    retry={}
    if report.is_file():
        prior=read_json(report)
        if prior.get("policy")==policy and prior.get("speed")==speed:
            retry=dict(prior.get('retryGeneration',{}))
            if prior.get('status')=='blocked':
                for cid in {c['chunkId'] for c in chunks}:
                    rows=[t for t in prior['candidates'] if t['chunk']==cid]
                    if rows and all(t['issues'] for t in rows):
                        retry[cid]=retry.get(cid,0)+1
    folder=episode/'input/.fish-selection'
    folder.mkdir(parents=True,exist_ok=True)
    target=(fish_delivery.ANCHOR_PACE if delivery else 6.8) if speed==1.37 else 6.25
    groups=[]
    ref_hash=digest(reference.read_bytes())
    def request(chunk,n):
        cid=chunk['chunkId']
        key=digest(json.dumps([policy,SETTINGS,client.transcript,ref_hash,speed,chunk['fishText'],
                               nonce if cid in forced else (str(retry.get(cid,''))+str(chunk.get('retake',''))),n],ensure_ascii=False).encode())
        path=folder/(key+'.wav')
        receipt=path.with_suffix('.json')
        if path.exists() and receipt.exists():
            meta=read_json(receipt)
            if meta.get('sha256')==digest(path.read_bytes()):
                return dict(path=path,meta=meta,chunk=chunk,number=n)
        data,meta=client.synthesize(chunk['fishText'],speed,episode.name+':'+key,
                                    chunk_id=cid,pace_retry=n>1)
        sr,seconds=clip_facts(data)
        if sr!=44100:raise ValueError('Unexpected Fish PCM format')
        meta.update(sha256=digest(data),durationSec=seconds)
        path.write_bytes(data)
        atomic_json(receipt,meta)
        return dict(path=path,meta=meta,chunk=chunk,number=n)

    for c in chunks:
        cid=c['chunkId']
        if cid in fixed:
            path,meta=fixed[cid]
            groups.append([dict(path=path,meta=meta,chunk=c,number=0)])
            continue
        print('Fish candidate pair',cid,speed,flush=True)
        group=[request(c,1)]
        try:group.append(request(c,2))
        except (GatewayUnavailable,ValueError):print('Optional second take unavailable',cid,flush=True)
        groups.append(group)

    def evaluate(takes):
        if not takes:return
        metrics=inspect_takes(reference,[t['path'] for t in takes],folder)
        for t,m in zip(takes,metrics,strict=True):
            t['metrics']=m
            score(t,target)
            if delivery:
                result = fish_delivery.assess(fish_delivery.measure(t['path']), anchor,
                        first=t['chunk']['chunkId']==chunks[0]['chunkId'], seconds=t['meta']['durationSec'])
                t['delivery'] = result
                t['cost'] = round(t['cost'] + result['cost'], 4)
                t['issues'].extend(result['issues'])
    evaluate([t for g in groups for t in g])
    extra=[]
    for i,g in enumerate(groups):
        if g[0]['number']==0:continue
        previous=[p for p in groups[i-1] if 'issues' in p and not p['issues']] if i else []
        safe=[t for t in g if not t['issues'] and abs(t['rate']/target-1)<.12 and
              st(t['metrics']['onset'],t['metrics']['pitch'])<6 and
              not t.get('delivery',{}).get('retry')]
        if not safe or (previous and min(seam(a,b) for a in previous for b in safe)>4):
            try:
                third=request(g[0]['chunk'],3)
                g.append(third)
                extra.append(third)
            except (GatewayUnavailable,ValueError):
                if not delivery and all(t['issues'] for t in g):raise
    evaluate(extra)
    if delivery:
        # One last try only for groups that still have no good match after three reads.
        extra = []
        for group in groups:
            if len(group) == 3 and all(t['issues'] or t['delivery']['retry'] for t in group):
                try:
                    last = request(group[0]['chunk'],4)
                    group.append(last)
                    extra.append(last)
                except (GatewayUnavailable, ValueError):
                    print('Optional fourth take unavailable',group[0]['chunk']['chunkId'],flush=True)
        evaluate(extra)
    def summary(t):
        return dict(chunk=t['chunk']['chunkId'],number=t['number'],sha256=digest(t['path'].read_bytes()),
                    cost=t['cost'],rate=t['rate'],match=t['match'],issues=t['issues'],
                    **({'delivery': t['delivery']} if delivery else {}),
                    **{k:v for k,v in t['metrics'].items() if k not in ('embedding','policy')})
    audit=dict(policy=policy,retryGeneration=retry,speed=speed,referenceSha256=ref_hash,candidates=[summary(t) for g in groups for t in g])
    if delivery:
        audit['deliveryReference'] = dict(sha256=fish_delivery.ANCHOR_SHA,rate=round(target,3),
            path=fish_delivery.SAMPLE,full=anchor['full'],opening=anchor['opening'])
    try:chosen=best_path(groups)
    except ValueError:
        atomic_json(report,dict(audit,status='blocked'))
        raise
    warnings=[]
    for a,b in zip(chosen,chosen[1:]):
        x,y=a['metrics'],b['metrics']
        if st(x['tail'],y['head'])>3 or abs(b['rate']/a['rate']-1)>.10 or st(y['onset'],y['pitch'])>6:
            warnings.append(b['chunk']['chunkId'])
    if delivery:
        audit['listenDelivery'] = [dict(chunk=t['chunk']['chunkId'],offsetMs=t['delivery']['weakestMs'],
                                        needsAttention=t['delivery']['retry']) for t in chosen]
        print('Compare opening and each group with:', fish_delivery.ANCHOR,flush=True)
    if warnings:print('Listen at Fish boundaries:',warnings,flush=True)
    atomic_json(report,dict(audit,status='selected',listenBefore=warnings,chosen=[summary(t) for t in chosen]))
    return chosen
