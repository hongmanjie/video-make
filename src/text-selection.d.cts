import type {TextSelectionPlan} from "./types";
export function fitReadmeTiming(plan:TextSelectionPlan,duration:number):TextSelectionPlan;
export function readmeCameraPose(plan:TextSelectionPlan,sw:number,sh:number,width:number,height:number,elapsedMs:number,refined?:boolean,centeredEvidence?:boolean,edgeToEdge?:boolean):{x:number;y:number;scale:number;rotateX:number;rotateY:number;rotateZ:number;progress:number};
export function textDragState(row:Pick<TextSelectionPlan['selections'][number],'bounds'|'startMs'|'durationMs'>,elapsedMs:number):{draw:number;pressed:boolean;cursor:{x:number;y:number};opacity:number};
export function readmeSelectionState(plan:TextSelectionPlan,elapsedMs:number,quickDrag?:boolean):null|{id:string;bounds:{x:number;y:number;width:number;height:number};draw:number;lift:number;liftElapsedMs:number;pressed:boolean;cursor:{x:number;y:number};opacity:number;finished:boolean};
