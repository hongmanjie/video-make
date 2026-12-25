import type {VisualShot,EvidenceMedia,MediaScroll} from './types';
import type {SourceFocusPlan} from './SourceFocus';
export type ReadingClock={offsetMs:number;durationMs:number;annotationOffsetMs:number;annotationDurationMs:number;selectionOffsetMs:number;selectionDurationMs:number;settledPost?:boolean};
export function readingClocks(shots:VisualShot[],fps?:number,carrySelection?:boolean,continuousEvidence?:boolean):ReadingClock[];
export function scrollPose(elapsedMs:number,durationMs:number,scroll:MediaScroll,maxScroll:number):{offset:number;progress:number;scale:number};
export function readingViewportPose(elapsedMs:number,durationMs:number,scroll:MediaScroll,sourceWidth:number,sourceHeight:number,stageWidth:number,stageHeight:number,entryMs?:number,refined?:boolean):{x:number;y:number;width:number;height:number;scale:number;progress:number;settled:boolean}|null;
export function viewportMask(width:number,height:number,edges:{left?:number;right?:number;top?:number;bottom?:number},progress:number):{maskImage:string;maskComposite:'intersect'}|undefined;
export function isReadingFocus(plan:SourceFocusPlan|undefined,media:EvidenceMedia|undefined|null,previous:EvidenceMedia|undefined|null):boolean;
