import React from 'react'
export const AbsoluteFill=({style,children,...rest})=><div {...rest} style={{position:'absolute',top:0,left:0,right:0,bottom:0,width:'100%',height:'100%',display:'flex',flexDirection:'column',...style}}>{children}</div>
export const useVideoConfig=()=>({width:1080,height:1920,fps:30});
const Frame=React.createContext(-1)
export const Freeze=({frame,children})=><Frame.Provider value={frame}>{children}</Frame.Provider>
export const useCurrentFrame=()=>{const t=React.useContext(Frame);return t>=0?t:window.index}
