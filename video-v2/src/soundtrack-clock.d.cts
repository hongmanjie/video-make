export type MusicClockPlan = {pauseWindows?: {startMs:number;endMs:number}[]; offsetMs?:number; musicDurationMs?:number};
export function musicClockAt(programMs:number, plan?:MusicClockPlan): {musicTimeMs:number; absoluteMusicMs:number; paused:boolean};
