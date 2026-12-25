import React from 'react';
import {Img, staticFile} from 'remotion';
import type {EvidenceMedia, TextSelectionPlan} from './types';
import {fitReadmeTiming, readmeCameraPose, readmeSelectionState} from './text-selection.cjs';
import {SourcePointer,TextDrag} from './SourcePointer';
import {SourceTranslationOverlay,SourceTranslationLabel} from './SourceTranslationOverlay';
import {IN_PLACE_GROWTH, TextGlass} from './TextGlass';
import {viewportMask} from './visual-reading.cjs';

function liftAmount(plan:TextSelectionPlan, row:TextSelectionPlan['selections'][number] | undefined, amount:number, elapsedMs:number, durationMs:number) {
  const next = row ? plan.selections[plan.selections.indexOf(row)+1] : undefined;
  const finish = Math.min(durationMs,row?.endMs??durationMs,next ? next.startMs-(next.treatment==='lift'?0:340) : durationMs);
  return amount * Math.min(1,Math.max(0,finish-elapsedMs)/150);
}

export function stackedQuoteOpacity(plan:TextSelectionPlan, elapsedMs:number, durationMs:number) {
  const timed = fitReadmeTiming(plan,durationMs);
  const active = readmeSelectionState(timed,elapsedMs);
  const row = timed.selections.find(selection=>selection.id===active?.id);
  return row?.layout==='stacked' ? liftAmount(timed,row,active?.lift??0,elapsedMs,durationMs) : 0;
}

/** One measured source view for post framing, browser selection and raised text. */
export const TextSelection: React.FC<{media: EvidenceMedia;width:number;height:number;elapsedMs:number;durationMs:number;flat?:boolean;refined?:boolean;inPlace?:boolean;centeredEvidence?:boolean;edgeToEdge?:boolean;settledPost?:boolean;quickDrag?:boolean}> = ({media,width,height,elapsedMs,durationMs,flat,refined,inPlace,centeredEvidence,edgeToEdge,settledPost,quickDrag}) => {
  const plan=fitReadmeTiming(media.textSelection!,durationMs);
  const sw=plan.sourceWidth,sh=plan.sourceHeight;
  const p=readmeCameraPose(plan,sw,sh,width,height,settledPost ? Infinity : elapsedMs,refined,centeredEvidence,edgeToEdge);
  const s=readmeSelectionState(plan,elapsedMs,quickDrag);
  const row = s ? plan.selections.find(selection=>selection.id===s.id) : undefined;
  const source=(filter?: string)=><div style={{position:'absolute',inset:0,width:sw,height:sh,filter}}>
    <Img src={staticFile(media.asset)} style={{position:'absolute',inset:0,width:sw,height:sh,maxWidth:'none'}}/>
    <SourceTranslationOverlay treatment={media.viewerTextTreatment} sourceWidth={sw} sourceHeight={sh}/>
  </div>;
  const blurRemaining = row && plan.contextHoldMs !== undefined
    ? Math.min(durationMs-elapsedMs, row.startMs+row.durationMs+plan.contextHoldMs+220-elapsedMs) : durationMs-elapsedMs;
  const clearDuration = plan.contextHoldMs === undefined ? 160 : 220;
  const lift = liftAmount(plan,row,s?.lift??0,elapsedMs,durationMs);
  const blur=plan.attention==='blur-context' && s
    ? Math.min(1,Math.max(s.draw,row?.endMs === undefined ? s.lift : lift)/.56)*Math.min(1,Math.max(0,blurRemaining)/clearDuration) : 0;
  const sharp=s&&blur>0?s.bounds:null;
  const stacked = !inPlace && row?.layout === 'stacked' && lift > 0 ? row.lines : undefined;
  const stackedPlan = !inPlace && plan.selections.some(item=>item.layout === 'stacked');
  const label = s && lift > 0 && !stacked ? s.bounds : null;
  const post = plan.preset === 'side-turn-text-select-v1' ? null : plan.cameraBounds;
  const view = post ?? {x:0,y:0,width:sw,height:sh};
  // Keep the complete original text inside the measured view and the output stage.
  let safeGrowth = 0;
  let originX: number | undefined;
  const clearance = centeredEvidence ? row?.glassClearance : undefined;
  if (label) {
    const left = Math.min(label.x-view.x,label.x+p.x/p.scale,clearance?.left??Infinity);
    const right = Math.min(view.x+view.width-label.x-label.width,(width-p.x)/p.scale-label.x-label.width,clearance?.right??Infinity);
    const verticalRoom = Math.min(label.y-view.y,view.y+view.height-label.y-label.height,
      label.y+p.y/p.scale,(height-p.y)/p.scale-label.y-label.height);
    const edge = 7/p.scale;
    const leftRoom = Math.max(0,left-edge), rightRoom = Math.max(0,right-edge);
    const horizontalRoom = centeredEvidence ? leftRoom+rightRoom : 2*Math.min(left,right);
    safeGrowth = Math.max(0,Math.min(inPlace ? IN_PLACE_GROWTH : refined ? .32 : .10,
      horizontalRoom/label.width,verticalRoom/label.height));
    if (centeredEvidence) {
      // A line close to an edge grows inward around a point on the original text.
      const extra = label.width*safeGrowth;
      originX = extra > 0 ? Math.min(leftRoom/extra,Math.max(.5,1-rightRoom/extra)) : .5;
    }
  }
  const sourcePlane: React.CSSProperties = {
    position:'absolute', left:p.x, top:p.y, width:sw, height:sh, scale:p.scale, transformOrigin:'0 0',
  };
  let postMask: string | undefined;
  let softEdges: React.CSSProperties | undefined;
  if (post) {
    const left = p.x + post.x*p.scale;
    const top = p.y + post.y*p.scale;
    const right = width-left-post.width*p.scale, bottom = height-top-post.height*p.scale;
    if (refined) {
      softEdges = viewportMask(width,height,{left,right,top,bottom},p.progress);
    } else if (!refined) {
      const inset = (distance: number) => `${Math.max(0,distance-12)*p.progress}px`;
      postMask = `inset(${inset(top)} ${inset(right)} ${inset(bottom)} ${inset(left)}${flat ? '' : ' round 10px'})`;
    }
  }
  const stack = stacked?.length ? (() => {
    const lines: (typeof stacked)[] = [];
    for (const part of stacked) {
      if (part.joinPrevious && lines.length) lines[lines.length - 1].push(part);
      else lines.push([part]);
    }
    const widest = Math.max(...lines.map(line => line.reduce((sum, part) => sum + part.bounds.width + 2, -2)));
    const scale = Math.min(1.65, (width - 138) / widest);
    const gap = 17;
    const blockWidth = widest * scale + 48;
    const blockHeight = lines.reduce((sum, line) => sum + Math.max(...line.map(part => part.bounds.height)) * scale, 0) + (lines.length - 1) * gap + 32;
    const pixels = <div style={{display:'flex', flexDirection:'column', alignItems:'flex-start', gap, padding:'16px 24px'}}>
      {lines.map((line, rowIndex) => <div key={rowIndex} style={{display:'flex',alignItems:'center',gap:2*scale}}>
        {line.map(({text,bounds}, partIndex) => <div key={partIndex} aria-label={text} style={{
          position:'relative', flexShrink:0, width:bounds.width * scale, height:bounds.height * scale, overflow:'hidden', mixBlendMode:'multiply',
        }}>
          <div style={{position:'absolute', left:-bounds.x*scale, top:-bounds.y*scale, scale, transformOrigin:'0 0'}}>
            {source()}
          </div>
        </div>)}
      </div>)}
    </div>;
    return <div data-stacked-source-quote={row?.id} style={{position:'absolute',inset:0,opacity:lift,pointerEvents:'none',overflow:'hidden'}}>
      <div style={{position:'absolute',left:(width-blockWidth)/2,top:(height-blockHeight)/2+(1-lift)*13,width:blockWidth,height:blockHeight}}>
        <TextGlass id={s?.id} bounds={{x:0,y:0,width:blockWidth,height:blockHeight}} source={pixels}
          pixelScale={1} growth={.065} lift={lift} elapsedMs={s?.liftElapsedMs??0} refined={refined}/>
      </div>
    </div>;
  })() : null;
  const viewportStyle: React.CSSProperties = {position:'relative',width,height,perspective:1850,clipPath:postMask,
    opacity:stacked ? 1 - lift : 1,...softEdges};
  const contextBlur = stackedPlan && post ? Math.max(0,(p.progress-.30)/.70)*5 : 0;
  return <div data-context-focus={sharp ? 'blur-context' : undefined} data-text-selection={plan.preset}
    style={{position:'relative',width,height,overflow:stackedPlan?'hidden':undefined}}>
    <div style={viewportStyle}>
    <div data-camera-side={plan.side} style={{position:'absolute',inset:0,transformOrigin:'50% 50%',transform:`rotateX(${p.rotateX}deg) rotateY(${p.rotateY}deg) rotateZ(${p.rotateZ}deg)`}}>
      <div style={{...sourcePlane,borderRadius:flat ? 0 : 12/p.scale,overflow:'hidden',
        boxShadow:flat ? undefined : `0 ${28/p.scale}px ${70/p.scale}px #00000040`}}>
        {source(blur>0||contextBlur>0?`blur(${(blur*(inPlace ? 3.5 : 6.5)+contextBlur)/p.scale}px) brightness(${1-blur*(inPlace ? .025 : .08)})`:undefined)}
        {sharp?<div data-sharp-target style={{position:'absolute',left:sharp.x,top:sharp.y,width:sharp.width,height:sharp.height,overflow:'hidden'}}>
          <div style={{position:'absolute',left:-sharp.x,top:-sharp.y,width:sw,height:sh}}>{source()}</div>
        </div>:null}
        {quickDrag ? null : s&&s.draw>0&&s.lift<1&&plan.attention==='blur-context'?<div data-browser-text-selection={s.id} style={{
          position:'absolute',left:s.bounds.x,top:s.bounds.y,width:s.bounds.width*s.draw,height:s.bounds.height,
          background:'rgba(86,151,241,.31)',opacity:1-s.lift,pointerEvents:'none'}}/>:s&&s.draw>0&&s.lift<1?<div data-browser-text-selection={s.id} style={{position:'absolute',left:s.bounds.x,top:s.bounds.y,width:s.bounds.width*s.draw,height:s.bounds.height,overflow:'hidden',background:'#245DC7',opacity:1-s.lift}}>
          <div style={{position:'absolute',left:-s.bounds.x,top:-s.bounds.y,width:sw,height:sh,mixBlendMode:'screen'}}>{source('grayscale(1) invert(1) contrast(3) brightness(1.2)')}</div>
        </div>:null}
      </div>
      {label ? <div style={{...sourcePlane,pointerEvents:'none'}}>
        <TextGlass id={s?.id} bounds={label} source={source()} pixelScale={p.scale}
          growth={safeGrowth} originX={originX} clearance={clearance} lift={lift} elapsedMs={s?.liftElapsedMs??0} refined={refined} />
      </div> : null}
      {s && quickDrag ? <TextDrag width={width} height={height} draw={s.draw} pressed={s.pressed}
        cursorOpacity={s.opacity} selectionOpacity={1-s.lift}
        bounds={{x:p.x+s.bounds.x*p.scale,y:p.y+s.bounds.y*p.scale,width:s.bounds.width*p.scale,height:s.bounds.height*p.scale}}
        cursor={{x:p.x+s.cursor.x*p.scale,y:p.y+s.cursor.y*p.scale}}/> : s?<svg width={width} height={height} data-text-drag-pressed={s.pressed} style={{position:'absolute',inset:0,overflow:'visible',opacity:s.opacity}}>
        <SourcePointer x={p.x+s.cursor.x*p.scale} y={p.y+s.cursor.y*p.scale} width={width} height={height} pressed={s.pressed} pressProgress={s.draw}/>
      </svg>:null}
    </div>
    </div>
    {stack}
    <SourceTranslationLabel treatment={media.viewerTextTreatment}/>
  </div>;
};
