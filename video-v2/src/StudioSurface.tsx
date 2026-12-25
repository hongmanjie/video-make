import React from 'react';
import {AbsoluteFill} from 'remotion';
import type {Timeline,EvidenceMedia} from './types';
import {DesktopStyle} from './MacDesktop';

type Studio=NonNullable<Timeline['studio']>;
export const StudioContext=React.createContext<Studio|undefined>(undefined);
export const SurfaceContext=React.createContext<string|undefined>(undefined);

// Keep the renderer, overlays and source coordinates in their native space.
// Only a verified plain still may grow through its own empty margin.
export const StudioSurface:React.FC<{
  media:EvidenceMedia;width:number;height:number;stage:number;children:React.ReactNode;
}> = ({media,width,height,stage,children})=>{
  const studio=React.useContext(StudioContext);
  const {light}=React.useContext(DesktopStyle);
  const fit=media.kind==='image' && !media.scroll && !media.textSelection && !media.camera &&
    !media.focusPush && !media.stageFill && (media.fit ?? 'contain')==='contain'
    ? studio?.surfaces[media.asset] : undefined;
  const wide=fit && width<stage;
  const scale=wide ? fit.width/width : 1;
  const paper=fit?.paper ?? fit?.edges?.map((strip,i)=>
    'linear-gradient(to bottom,'+strip.join(',')+') '+(i?'right':'left')+' center/51% 100% no-repeat').join(',');
  const film=studio && !light && media.kind==='video';
  return <AbsoluteFill style={{background:media.stageMatte ?? (film?'linear-gradient(135deg,#151d38,#10162b 40%,#231d3b)':undefined)}}>
    {wide && paper && <div style={{position:'absolute',width:stage,height:fit.height,top:(height-fit.height)/2,background:paper}}/>}
    <div style={{position:'absolute',width,left:(stage-width)/2+(fit?.offsetX??0),top:0,height,overflow:'hidden',
      transform:scale!==1?'scale('+scale+')':undefined}}>
      <SurfaceContext.Provider value={paper}>{children}</SurfaceContext.Provider>
    </div>
  </AbsoluteFill>;
};
