import React from 'react';
import {AbsoluteFill,Img,staticFile,useCurrentFrame,useVideoConfig} from 'remotion';
import {attachmentPose,attachmentRestorePose,coverUpPose,rollUpPose,openingPose,transitionRegion,impactPose,type AttachmentRestore} from './image-transition.cjs';
import {LayoutContext} from './VisualV5';
import {SourceTranslationOverlay} from './SourceTranslationOverlay';
import type {EvidenceMedia} from './types';

export type ImageSwitchPlan={id:string;previousId:string;startMs:number;durationMs:number;
  preset:'stack-roll-up-v2' | 'stack-cover-up-v1' | 'evidence-snap-v1' | 'attachment-reveal-v1';
  attachment?: NonNullable<EvidenceMedia['attachmentReveal']>['thumbnail'];
  overviewInset?:number;
  detailBounds?: NonNullable<EvidenceMedia['attachmentReveal']>['detailBounds'];
  restore?:AttachmentRestore;videoLeadFrames?:number};

/** One physical moving edge, each source retains its own contain geometry. */
export const ImageTransition:React.FC<{media:EvidenceMedia;previousMedia?:EvidenceMedia;previous?:React.ReactNode;
  children:React.ReactNode;width:number;height:number;durationMs:number;opening?:boolean;openingPreset?:string;
  fullSurface?: boolean;refined?:boolean;switchPlan?:ImageSwitchPlan;
  attachmentViewports?:{source:number;target:number;centeredEvidence?:boolean}}>=({media,previousMedia,previous,children,width,height,durationMs,opening=false,openingPreset,fullSurface,refined,switchPlan,attachmentViewports})=>{
  const frame=useCurrentFrame(),{fps}=useVideoConfig();
  const preset = switchPlan?.preset;
  const {safeReading}=React.useContext(LayoutContext);
  if (preset === 'attachment-reveal-v1' && previousMedia && switchPlan?.attachment) {
    const thumbnail = switchPlan.attachment;
    const restore=switchPlan.restore;
    const elapsed=frame*1000/fps;
    const revealTime=Math.max(0,elapsed-(restore?.durationMs??0));
    const restored=restore ? attachmentRestorePose(previousMedia,restore,width,height,attachmentViewports?.source??width,elapsed) : undefined;
    let post=previous;
    if (restore && restored) {
      const [left,top,right,bottom]=restored.edges;
      post=<AbsoluteFill style={{background:previousMedia.stageMatte,
        perspective:1850,clipPath:`inset(${top}px ${width-right}px ${height-bottom}px ${left}px)`}}>
        <AbsoluteFill style={{transform:`rotateX(${restored.rotateX}deg) rotateY(${restored.rotateY}deg) rotateZ(${restored.rotateZ}deg)`}}>
          <div style={{position:'absolute',left:restored.x,top:restored.y,width:restore.width,height:restore.height,
            scale:restored.scale,transformOrigin:'0 0'}}>
            <Img src={staticFile(restore.asset)} style={{position:'absolute',inset:0,width:'100%',height:'100%'}}/>
            {restore.asset===previousMedia.asset && <SourceTranslationOverlay treatment={previousMedia.viewerTextTreatment}
              sourceWidth={restore.width} sourceHeight={restore.height}/>}
          </div>
        </AbsoluteFill>
      </AbsoluteFill>;
      if (elapsed<restore.durationMs) return <AbsoluteFill data-attachment-phase="restore" style={{overflow:'hidden'}}>
        {/* The two layers have different transforms once the pullback starts. */}
        {frame===0 ? previous : post}
      </AbsoluteFill>;
    }
    const p = attachmentPose(media,previousMedia,thumbnail,width,height,revealTime,durationMs,refined,switchPlan.detailBounds,
      {source:attachmentViewports?.source??width,target:switchPlan.overviewInset ? width-2*switchPlan.overviewInset : attachmentViewports?.target??width,
        centeredEvidence:attachmentViewports?.centeredEvidence,restored,videoLead:!!switchPlan.videoLeadFrames});
    if (p.progress >= 1) return <AbsoluteFill>{children}</AbsoluteFill>;
    const a = p.aperture;
    const round = (refined ? 9 : 6) * (1-p.progress) + (safeReading ? 16*Math.sin(Math.PI*p.progress):0);
    const clip = `inset(${Math.max(0,a.y)}px ${Math.max(0,width-a.x-a.width)}px ${Math.max(0,height-a.y-a.height)}px ${Math.max(0,a.x)}px round ${round}px)`;
    if (refined) {
      if (frame === 0) return <AbsoluteFill data-image-transition={preset}>{post}</AbsoluteFill>;
      const {entry,thumbnailPose:thumb}=p;
      const clipShadow = Math.sin(Math.PI*p.progress);
      return <AbsoluteFill data-image-transition={preset} style={{overflow:'hidden',isolation:'isolate'}}>
        <AbsoluteFill style={{opacity:p.postOpacity}}>
          {post}
          <div aria-hidden style={{position:'absolute',left:entry.x,top:entry.y,width:entry.width,height:entry.height,
            background:'#fff',borderRadius:9,opacity:p.released}} />
        </AbsoluteFill>
        <div aria-hidden style={{position:'absolute',left:a.x,top:a.y,width:a.width,height:a.height,
          borderRadius:round,opacity:clipShadow*.7,boxShadow:safeReading?'0 17px 39px #11143680,0 0 0 2px #f5feff':'0 9px 26px #1720383b'}} />
        <AbsoluteFill style={{clipPath:clip}}>
          <AbsoluteFill style={{translate:`${p.x}px ${p.y}px`,scale:p.scale,transformOrigin:'0 0'}}>{children}</AbsoluteFill>
          {p.detailOpacity<1 && <div style={{position:'absolute',left:thumb.x,top:thumb.y,
            width:thumbnail.width,height:thumbnail.height,opacity:1-p.detailOpacity,overflow:'hidden',
            transformOrigin:'0 0',transform:`scale(${thumb.width/thumbnail.width}, ${thumb.height/thumbnail.height})`}}>
            <Img src={staticFile(restore?.asset??previousMedia.asset)} style={{position:'absolute',left:-thumbnail.x,top:-thumbnail.y,
              width:restore?.width??previousMedia.imageWidth,height:restore?.height??previousMedia.imageHeight}}/>
          </div>}
        </AbsoluteFill>
      </AbsoluteFill>;
    }
    return <AbsoluteFill data-image-transition={preset} style={{overflow:'hidden'}}>
      <AbsoluteFill style={{opacity:1-p.progress}}>{previous}</AbsoluteFill>
      <AbsoluteFill style={{clipPath:clip,opacity:Math.min(1,.15+p.progress*5)}}>
        <AbsoluteFill style={{translate:`${p.x}px ${p.y}px`,scale:p.scale,transformOrigin:'0 0'}}>{children}</AbsoluteFill>
      </AbsoluteFill>
    </AbsoluteFill>;
  }
  if (!opening && preset === 'evidence-snap-v1') {
    const progress = Math.min(1, Math.max(0, frame * 1000 / fps / durationMs));
    if (progress >= 1) return <AbsoluteFill>{children}</AbsoluteFill>;
    const incoming = Math.min(1, Math.max(0, (progress - .22) / .78));
    return <AbsoluteFill data-image-transition={preset} style={{overflow:'hidden'}}>
      {progress < .22 ?
        <AbsoluteFill style={{opacity:1-progress/.22,filter:`blur(${3*progress/.22}px)`}}>{previous}</AbsoluteFill> :
        <AbsoluteFill style={{opacity:.6+.4*incoming,translate:`0 ${7*(1-incoming)**2}px`}}>{children}</AbsoluteFill>}
    </AbsoluteFill>;
  }
  if(opening&&openingPreset==='impact-reveal-v2'){
    const p=impactPose(frame*1000/fps,durationMs);
    return <AbsoluteFill data-image-transition="impact-reveal-v2" style={{isolation:'isolate',overflow:'hidden'}}>
      <AbsoluteFill style={{scale:p.scale,translate:`0px ${p.y}px`,opacity:p.opacity,filter:`blur(${p.blur}px)`,transformOrigin:'50% 50%'}}>{children}</AbsoluteFill>
    </AbsoluteFill>;
  }
  const r=fullSurface ? {x:0,y:0,width,height} : transitionRegion(media,opening?undefined:previousMedia,width,height);
  const pose=(opening?openingPose:preset==='stack-roll-up-v2'?rollUpPose:coverUpPose)(frame*1000/fps,durationMs,r.height);
  if(pose.complete)return <AbsoluteFill>{children}</AbsoluteFill>;
  const boundary=r.y+pose.incomingClipTop;
  const lower=Math.max(0,height-r.y-r.height);
  return <AbsoluteFill data-image-transition={opening?'evidence-rise-v1':preset??'stack-cover-up-v1'} style={{isolation:'isolate',overflow:'hidden'}}>
    {!opening&&previous?<AbsoluteFill style={{clipPath:`inset(${r.y}px 0px ${height-boundary}px 0px)`}}>
      <AbsoluteFill style={{translate:`0px ${pose.previousY}px`,scale:pose.previousScale,transformOrigin:'50% 0%'}}>{previous}</AbsoluteFill>
    </AbsoluteFill>:null}
    <AbsoluteFill style={{clipPath:`inset(${boundary}px 0px ${lower}px 0px)`}}>
      <AbsoluteFill style={{translate:`0px ${pose.incomingY}px`,opacity:pose.opacity}}>{children}</AbsoluteFill>
    </AbsoluteFill>
    {safeReading && preset==='stack-roll-up-v2' && <div aria-hidden style={{position:'absolute',left:0,top:boundary-31,
      height:33,width:r.width,opacity:Math.sin(Math.PI*pose.progress),background:'linear-gradient(transparent,#1b14361c 93%,#f5f1ffda)'}}/>}
    <div aria-hidden style={{position:'absolute',left:r.x,top:boundary,width:r.width,height:1.5,pointerEvents:'none',
      opacity:Math.sin(Math.PI*pose.progress)*.25,background:'linear-gradient(90deg,transparent,#d7caee,transparent)',boxShadow:'0 -10px 22px #09031266'}}/>
  </AbsoluteFill>;
};
