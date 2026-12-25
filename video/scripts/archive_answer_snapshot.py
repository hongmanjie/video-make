"""Archive observed DOM/CSS for answer-layout scrolling; never emulate a function.

Input is a read-only snapshot of an already loaded original page. Original text,
image files, CSS rules and DOM attributes remain bound in the receipt. Scripts
are omitted from the offline snapshot, so it cannot certify click/calculation
behavior. This recovery avoids loading the same broken remote JS chunk again.
"""
import argparse, hashlib, json, re, shutil, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot',required=True)
    p.add_argument('--output-dir',required=True)
    p.add_argument('--bundle',help='Observed browser pageAssets bundle; reuse native cached image bytes.')
    p.add_argument('--cache-receipt',help='Reuse hash-verified resources from an earlier archive of this same observed source.')
    args=p.parse_args()
    source=Path(args.snapshot).resolve(); snapshot=json.loads(source.read_text(encoding='utf-8-sig'))
    if not snapshot.get('module') or not snapshot.get('styles') or any(s.get('error') or '[Truncated]' in s.get('css','') or
        ('cssLength' in s and len(s.get('css',''))!=s['cssLength']) for s in snapshot.get('styles',[])):
        raise ValueError('Missing observed answer module or inaccessible original styles. Capture a complete loaded source.')
    if len(snapshot['module']) != 1 or '[Truncated]' in snapshot['module'][0].get('html',''):
        raise ValueError('Select exactly one complete observed answer module; truncated UI is not usable.')
    out=Path(args.output_dir).resolve()
    if (out/'index.html').exists() or (out/'archive.receipt.json').exists():
        raise ValueError('Archive already exists. Preserve its capture bindings and choose a new output directory.')
    out.mkdir(parents=True,exist_ok=True)
    sheets=[]
    for sheet in snapshot['styles']:
        code=sheet['css']
        for token in re.findall(r'url\(([^)]+)\)',code):
            raw=token.strip(' \"\'')
            if not raw.startswith('data:'): code=code.replace(raw,urljoin(sheet.get('url') or snapshot['url'],raw))
        sheets.append(code)
    css='\n'.join(sheets)
    html=snapshot['html']
    urls={i['src'] for i in snapshot.get('images',[]) if i.get('src') and i.get('complete') and i.get('naturalWidth',0)>0}
    bundle=json.loads(Path(args.bundle).read_text(encoding='utf-8-sig')) if args.bundle else {}
    bundled={a['url']:a for a in bundle.get('assets',[])}
    cache_path=Path(args.cache_receipt).resolve() if args.cache_receipt else None
    cache=json.loads(cache_path.read_text(encoding='utf-8-sig')) if cache_path else {}
    if cache and (cache.get('status') != 'archived' or cache.get('sourceUrl') != snapshot['url']):
        raise ValueError('Archive cache source differs from the observed publication.')
    cached={r['url']:r for r in cache.get('resources',[])}
    # Only download actual image/font URLs exposed by the observed source.
    for face in re.findall(r'@font-face\s*\{[^}]*\}',css):
        if 'OpenAI' not in face: continue  # The answer has no math/digital font content.
        for token in re.findall(r'url\(([^)]+)\)',face):
            url=token.strip(' \"\'')
            if re.search(r'\.(woff2?|ttf|otf)(?:[?#]|$)',url): urls.add(url)
    def download(url):
        file=out/('source-'+hashlib.sha256(url.encode()).hexdigest()[:20]+Path(url.split('?')[0]).suffix)
        if url in bundled:
            shutil.copy2(bundled[url]['path'],file)
            return {'url':url,'file':file.name,'sha256':sha(file),'mimeType':bundled[url]['contentType'],'acquiredFrom':'original-browser-asset-bundle'}
        if url in cached:
            original=(cache_path.parent/cached[url]['file']).resolve()
            if not original.is_relative_to(cache_path.parent) or sha(original)!=cached[url]['sha256']:
                raise ValueError('Original cached resource changed: '+url)
            if original != file: shutil.copy2(original,file)
            return {'url':url,'file':file.name,'sha256':sha(file),'acquiredFrom':'hash-verified-original-source-cache'}
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':snapshot['url']})
        with urllib.request.urlopen(req,timeout=20) as response:
            data=response.read();mime=response.headers.get_content_type()
        if mime=='text/html' or not data: raise ValueError('Source resource did not return media: '+url)
        file.write_bytes(data)
        return {'url':url,'file':file.name,'sha256':sha(file),'mimeType':mime}
    with ThreadPoolExecutor(max_workers=5) as pool: resources=list(pool.map(download,sorted(urls)))
    for r in resources:
        html=html.replace(r['url'],r['file']);css=css.replace(r['url'],r['file'])
        for token in re.findall(r'url\(([^)]+)\)',css):
            raw=token.strip(' \"\'')
            if urljoin(snapshot['url'],raw)==r['url']: css=css.replace(raw,r['file'])
    html=re.sub(r'<script\b[^>]*>[\s\S]*?</script\s*>','',html,flags=re.I)
    # Some loaded source sheets live beside lazy components in the body. Keep
    # every observed sheet, its order, and its separate parsing boundary when
    # isolating the answer; merging sheets can drop @import/@namespace rules.
    html=re.sub(r'<link\b(?=[^>]*\brel="stylesheet")[^>]*>','',html,flags=re.I)
    html=re.sub(r'<style\b[^>]*>[\s\S]*?</style\s*>','',html,flags=re.I)
    style_tags=[]
    for code in sheets:
        for r in resources: code=code.replace(r['url'],r['file'])
        style_tags.append(f'<style>{code}</style>')
    # Archive the complete observed answer element at its measured original
    # width. Surrounding menus/comparison panels are outside this capture scope;
    # their JS-controlled layout must not bleed into the evidence rectangle.
    module=snapshot['module'][0]
    module_html=module['html']
    for r in resources: module_html=module_html.replace(r['url'],r['file'])
    hidden_rule=re.search(r'\.sr-only\s*\{([^}]*)\}',css)
    if hidden_rule:
        # Retain accessibility text but bind its source visibility rule directly
        # when isolating the module from the publication's CSS layer context.
        module_html=module_html.replace('class="sr-only"',
          'class="sr-only" style="'+hidden_rule[1].strip().replace('"','&quot;')+'"')
    width=float(module['rect']['width'])
    # Diagnostic full-page HTML may be transport-truncated. Never silently keep
    # that surrounding page when isolating the separately complete answer.
    # Preserve observed root/body attributes and complete head metadata instead.
    root_tag=re.search(r'<html\b[^>]*>',html,re.I)
    head_match=re.search(r'<head\b[^>]*>([\s\S]*?)</head>',html,re.I)
    body_tag=re.search(r'<body\b[^>]*>',html,re.I)
    if not all((root_tag,head_match,body_tag)):
        raise ValueError('Observed root, complete head and body attributes are missing; reacquire the source snapshot.')
    variables=snapshot.get('inheritedCustomProperties') or {}
    if any(not str(k).startswith('--') or any(c in str(v) for c in '<>') for k,v in variables.items()):
        raise ValueError('Inherited theme variables must be observed CSS custom properties.')
    theme=';'.join(f'{k}:{v}' for k,v in variables.items()).replace('"','&quot;')
    html='<!doctype html>'+root_tag[0]+'<head>'+head_match[1]+'<base href="./">'+''.join(style_tags)+\
      '<style>html,body{margin:0;padding:0}</style></head>'+body_tag[0]+f'<main style="width:{width}px;{theme}">'+module_html+'</main></body></html>'
    index=out/'index.html';index.write_text(html,encoding='utf-8')
    receipt={'version':1,'status':'archived','sourceUrl':snapshot['url'],'sourceSnapshotFile':str(source),
      'sourceSnapshotSha256':sha(source),'archiveFile':str(index),'archiveSha256':sha(index),
      'resources':resources,'sourceScriptsExecuted':False,'demonstratesFunction':False,
      'captureScope':'complete-observed-answer-element','sourceModuleRect':module['rect'],
      'sourceModuleComplete':True,'sourceDiagnosticDocumentComplete':'[Truncated]' not in snapshot['html'] and '</body>' in snapshot['html'],
      'observedInheritedCustomProperties':variables,
      'surroundingPageOmitted':True,
      'sourceHiddenLabelRule':hidden_rule[1].strip() if hidden_rule else None,
      'unloadedSourceImages':[i['src'] for i in snapshot.get('images',[]) if not i.get('complete')],
      'allowedUse':'answer-scroll','sourceTextRewritten':False,'sourceGraphicsRecreated':False,
      'note':'Exact observed DOM and CSS are archived; original media downloaded without resizing. Inspect source/archived modules before recording. This is answer-layout footage, not a live functional demonstration.'}
    (out/'archive.receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'file':str(index),'receipt':str(out/'archive.receipt.json'),'resourceCount':len(resources)}))

if __name__=='__main__': main()
