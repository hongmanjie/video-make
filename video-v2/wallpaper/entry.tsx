import React from 'react'
import {createRoot} from 'react-dom/client'
import {flushSync} from 'react-dom'
import {AbsoluteFill,useVideoConfig,Freeze} from './compat'
import {DesktopStyle} from './MacDesktop'
import {MacWallpaper,isWallpaper} from './MacWallpapers'
import {Silk} from './Silk'
import {PurpleCodeRhythm} from './PurpleCodeRhythm'
import {RhythmicDots} from './RhythmicDots'
// AURORA_COMPONENT
const root=createRoot(document.getElementById('stage'))
window.paper=(motion:string,frame:number)=>{
 window.index=frame
 const light=isWallpaper(motion),timeMs=frame*1000/30
 flushSync(()=>root.render(<DesktopStyle.Provider value={{light,mac:true,timeMs,continuousPaper:light&&motion!=='mac-blue'}}><Aurora motion={motion} offsetMs={0} musicTimeMs={motion==='silk'?timeMs:timeMs%60000}/></DesktopStyle.Provider>))
}
