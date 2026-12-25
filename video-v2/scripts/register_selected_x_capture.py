"""Retain a real selected-post capture and print source/evidence fields; never approve QA."""
from pathlib import Path
import argparse,hashlib,json,re,shutil
from PIL import Image
from episode_paths import resolve_episode_dir
from selected_x_materials import canonical_post,METHOD,ORIGIN,BASIS

def urls(value):
    if isinstance(value,str):return {value} if canonical_post(value) else set()
    if isinstance(value,dict):return set().union(*(urls(v) for v in value.values())) if value else set()
    if isinstance(value,list):return set().union(*(urls(v) for v in value)) if value else set()
    return set()
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--date',required=True);parser.add_argument('--source-id',required=True)
    parser.add_argument('--post-url',required=True);parser.add_argument('--file',type=Path,required=True)
    parser.add_argument('--observation-file',type=Path,required=True);parser.add_argument('--name',required=True)
    parser.add_argument('--reason',required=True);args=parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+',args.name):raise ValueError('Use a simple capture name')
    episode=resolve_episode_dir(None,args.date);public=episode/'public'
    sources=json.loads((episode/'data/sources.json').read_text(encoding='utf-8-sig'));records=sources.get('sources',[]) if isinstance(sources,dict) else sources
    source=next((s for s in records if (s.get('source_id') or s.get('sourceId') or s.get('id'))==args.source_id),None)
    if not source or canonical_post(args.post_url) not in {canonical_post(u) for u in urls(source)}:
        raise ValueError('Capture only the original post already referenced by this selected source; no account/timeline lookup')
    observation=json.loads(args.observation_file.read_text(encoding='utf-8-sig'))
    if canonical_post(observation.get('url'))!=canonical_post(args.post_url):raise ValueError('Bind actual browser observation to this exact post')
    visible='\n'.join(str(a.get('text','')) for a in (observation.get('articles') or [])[:1])
    if not visible.strip() or not observation.get('observedAt') or not observation.get('method'):raise ValueError('Save the actual original-post DOM/screenshot observation first')
    with Image.open(args.file) as image:dimensions=list(image.size)
    asset=f'assets/selected-x/{args.name}{args.file.suffix.lower()}';target=public/asset;target.parent.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(args.file.read_bytes()).hexdigest()
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()!=digest:raise ValueError('Keep the existing capture; use a new name for changed original pixels')
    if args.file.resolve()!=target.resolve():shutil.copy2(args.file,target)
    observation_asset=f'assets/selected-x/{args.name}.observation.json';shutil.copy2(args.observation_file,public/observation_asset)
    receipt_asset=f'assets/selected-x/{args.name}.capture.json'
    receipt={'version':1,'actor':'production-ai','accessScope':'selected-original-post','sourceUrl':args.post_url,
        'selectedPublicationUrl':args.post_url,'originalPostRead':True,'observedAt':observation['observedAt'],
        'visibleText':visible,'observationMethod':observation['method'],'observationAsset':observation_asset,
        'originalAsset':asset,'originalSha256':digest,'originalDimensions':dimensions,'selectionReason':args.reason,
        'qualityStatus':'needs-review','sourceId':args.source_id}
    (public/receipt_asset).write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    result={'status':'retained-needs-review','sourceFields':{'url':args.post_url,'sourceOrigin':ORIGIN,'verificationBasis':BASIS,
        'originalPostRead':True,'readMethod':'selected-original-post-browser-read','checkedAt':observation['observedAt'],
        'supportingText':visible,'sourceUse':'statement-and-visual-evidence','selectedXCapture':{'receiptFile':receipt_asset}},
        'evidenceFields':{'asset':asset,'assetKind':'x-screenshot','captureUrl':args.post_url,'captureMethod':METHOD,
            'sourceId':args.source_id,'imageWidth':dimensions[0],'imageHeight':dimensions[1],'selectedXCapture':{'receiptFile':receipt_asset}},
        'next':'Use the actual source/phone review and source-bound emphasis; do not generate a source summary or claim this command approved viewing.'}
    (public/f'assets/selected-x/{args.name}.registration.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
