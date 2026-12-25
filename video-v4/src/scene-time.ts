import type {Lesson, LessonScene} from './types';

export function sceneTime(scene: LessonScene, time: number) {
  const local = time - scene.start;
  if (scene.kind.startsWith('llm-')) return local;
  const map = scene.motionMap;
  const segment = map?.findIndex((point, i) =>
    i < map.length - 1 && local >= point.actual && local <= map[i + 1].actual);
  if (!map || segment === undefined || segment < 0) return local;
  const [start, end] = [map[segment], map[segment + 1]];
  return start.design + (end.design - start.design) * (local - start.actual) / Math.max(.001, end.actual - start.actual);
}

export function landscapeTiming(lesson: Lesson, scene: LessonScene, time: number) {
  const local = time - scene.start;
  if (lesson.timingSource !== 'audio-aligned' || scene.kind.startsWith('llm-')) {
    return {time: local, closeUp:lesson.closeUp, shot:scene.shot, chat:scene.chat, exchange:scene.exchange, motionCues: scene.motionCues};
  }

  const motionCues = scene.motionCues.map(cue => {
    const beat = lesson.narration.find(part => part.id === cue.beatId && part.visualAnchor === scene.id);
    if (!beat) throw new Error('Missing aligned narration for motion cue ' + cue.beatId);
    return {...cue, at: beat.start - scene.start};
  });
  return {time: local, closeUp:lesson.closeUp, shot:scene.shot, chat:scene.chat, exchange:scene.exchange, motionCues};
}
