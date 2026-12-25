import React from 'react';
import {P} from './palette';

// video-v2's legacy base lattice: 24px pitch, 1.35px dot radius.
// Keep only its static texture; adapt the ink to v4's light paper.
// No ripple clock, colour cycling, drift or decorative English text.
export const SolidStudyBackground:React.FC=()=><svg aria-hidden="true" width="1080" height="1920" viewBox="0 0 1080 1920" style={{position:'absolute',inset:0,pointerEvents:'none'}}>
 <defs>
  <pattern id="v4-legacy-base-dots" width="24" height="24" patternUnits="userSpaceOnUse">
   <circle cx="12" cy="12" r="1.35" fill="#8F8876" fillOpacity=".26"/>
  </pattern>
 </defs>
 <rect width="1080" height="1920" fill={P.paper}/>
 <rect width="1080" height="1920" fill="url(#v4-legacy-base-dots)"/>
</svg>;
