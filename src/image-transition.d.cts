type Pose={progress:number;complete:boolean;incomingClipTop:number;incomingY:number;previousClipBottom:number;previousY:number;previousScale:number;opacity:number};
export function coverUpPose(elapsedMs:number,durationMs:number,height:number):Pose;
export const rollUpPose: typeof coverUpPose;
export function openingPose(elapsedMs:number,durationMs:number,height:number):Pose;
export function transitionRegion(media:unknown,previous:unknown,width:number,height:number):{x:number;y:number;width:number;height:number};

export function impactPose(elapsedMs:number,durationMs:number):{complete:boolean;scale:number;y:number;opacity:number;blur:number};
type Rect={x:number;y:number;width:number;height:number};
export type AttachmentRestore={asset:string;width:number;height:number;durationMs:number;crop:Rect;fromBounds:Rect;toBounds:Rect};
export function attachmentRestorePose(previous:unknown,restore:AttachmentRestore,width:number,height:number,sourceWidth:number,elapsedMs:number):
  {x:number;y:number;scale:number;edges:number[];rotateX:number;rotateY:number;rotateZ:number};
export function attachmentPose(media:unknown,previous:unknown,thumbnail:Rect,width:number,height:number,elapsedMs:number,durationMs:number,refined?:boolean,detailBounds?:Rect,viewports?:{source:number;target:number;centeredEvidence?:boolean;restored?:{x:number;y:number;scale:number};videoLead?:boolean}):
  {aperture:Rect;entry:Rect;thumbnailPose:Rect;scale:number;x:number;y:number;progress:number;detailOpacity:number;postOpacity:number;released:number};
