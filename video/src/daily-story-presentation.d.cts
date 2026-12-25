type SummaryCue = {chapter?:string;kind?:string;visualType?:string;topicShort?:string;topicBlurb?:string;sceneTitle?:string;sceneHeadlineLines?:string[];headlineLines?:string[];sceneBlocks?:{title:string;body:string}[];label?:string;accent?:string};
export function isStoryCue(cue: SummaryCue): boolean;
export function chapterOverview(cues: SummaryCue[]): {chapter:string;short:string;blurb:string;accent:string}[];
export function storySummary(cue: SummaryCue, scene?: SummaryCue): {headlineLines:string[];blocks:{title:string;body:string}[]};
export function overviewRows(count:number,height?:number): {top:number;gap:number;rowHeight:number;titleFontSize:number;bodyFontSize:number};
export function activeVisualCue<T>(cue:T,currentMs:number): T & {visualKey?:string;visualStartMs?:number;visualEndMs?:number};
