"""Import original bytes, compute a source-based focus rectangle and emit a reusable scene fragment."""
import argparse,json,shutil
from pathlib import Path
from PIL import Image
import workflow as w

def import_photo(episode,src,box,label,*,source=None,credit=None,use=None,start=None,points=None,capture=False,glyph=None,text_free=False,still=False):
    ep=w.episode(episode)
    if not (ep/'lesson.json').exists():raise ValueError('Start the requested episode first')
    with Image.open(src) as image:
        suffix={'PNG':'png','JPEG':'jpg','WEBP':'webp'}.get(image.format)
        if not suffix or image.getexif().get(274,1)!=1 or getattr(image,'is_animated',False):
            raise ValueError('Use a static upright PNG, JPEG or WebP')
        width,height=image.size
        image.load()
    x,y,bw,bh=box
    if x<0 or y<0 or bw<=0 or bh<=0 or x+bw>width or y+bh>height:raise ValueError('ROI outside source')
    digest=w.sha(src)
    name='evidence/'+digest[:20]+'.'+suffix
    for folder in [ep/'public',w.ROOT/'public/episodes'/episode]:
        file=folder/name;file.parent.mkdir(exist_ok=True,parents=True)
        if file.exists() and w.sha(file)!=digest:raise ValueError('Asset path already used by different bytes')
        if not file.exists():shutil.copyfile(src,file)
    row=dict(src=f'episodes/{episode}/{name}',aspect=width/height,focus=[x/width,y/height,bw/width,bh/height])
    if label:row['label']=label
    data=dict(kind='photo-focus',shot=dict(photos=[row]))
    if glyph is not None:row['minGlyph']=glyph
    if text_free:row['textFree']=True
    if source or credit or use or start or points or capture or still:
        if not source or not credit or not use:raise ValueError('Add --source, --credit and --use for an attributed original')
        sx,sy,sw,sh=(box if still else (start or (0,0,width,height)))
        row.update(source=source,credit=credit,use=use,still=still,points=[[u/width,v/height] for u,v in (points or [])])
        row['from']=[sx/width,sy/height,sw/width,sh/height]
        row['to']=row.pop('focus')
        data=dict(kind='source-plate',shot=dict(plates=[row],capture=capture))
    if data['kind']=='source-plate' or w.read(ep/'lesson.json').get('closeUp'):
        w.director.validate_shot(w.ROOT,dict(**data,id='import',start=0,end=4,motionCues=[dict(at=0,beatId='enter'),dict(at=1,beatId='focus')]),{},False,True)
    import hashlib
    token=hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()[:12]
    w.write(ep/'data'/f'photo-{digest[:14]}-{token}.json',dict(file=str(Path(src).resolve()),sha256=digest,size=[width,height],fragment=data))
    return data

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--episode',required=True)
    cli.add_argument('--file',type=Path,required=True)
    cli.add_argument('--rect',nargs=4,required=True,type=int,metavar=('X','Y','W','H'))
    cli.add_argument('--label')
    cli.add_argument('--source');cli.add_argument('--credit');cli.add_argument('--use')
    cli.add_argument('--start',nargs=4,type=int)
    cli.add_argument('--point',action='append',nargs=2,type=int)
    cli.add_argument('--capture',action='store_true')
    cli.add_argument('--still',action='store_true')
    category=cli.add_mutually_exclusive_group()
    category.add_argument('--glyph',type=float)
    category.add_argument('--text-free',action='store_true')
    args=cli.parse_args()
    print(json.dumps(import_photo(args.episode,args.file,args.rect,args.label,source=args.source,credit=args.credit,use=args.use,start=args.start,points=args.point,capture=args.capture,glyph=args.glyph,text_free=args.text_free,still=args.still),ensure_ascii=False,indent=2))

