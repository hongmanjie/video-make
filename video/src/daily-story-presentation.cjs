/** Only arrange approved display fields; never write or invent narration. */
const text = value => typeof value === 'string' ? value.trim() : '';
const lines = value => Array.isArray(value) ? value.map(text).filter(Boolean) : [];
const first = (...values) => values.map(text).find(Boolean) || '';
const isStoryCue = cue => !['fixedintro','intro'].includes(text(cue.kind).toLowerCase()) && !text(cue.kind).toLowerCase().startsWith('outro') && !['intro','outro'].includes(cue.visualType);

function chapterOverview(cues) {
  const stories = cues.filter(isStoryCue);
  const seen = new Set();
  return stories.flatMap(cue => {
    if (!cue.chapter || seen.has(cue.chapter)) return [];
    seen.add(cue.chapter);
    const chapter = stories.filter(item => item.chapter === cue.chapter);
    const short = first(...chapter.map(item => item.topicShort), cue.sceneTitle, ...lines(cue.sceneHeadlineLines), cue.label);
    const blurb = first(...chapter.map(item => item.topicBlurb), cue.sceneTitle, lines(cue.sceneHeadlineLines).join(' '), cue.label);
    return [{chapter:cue.chapter,short,blurb:blurb === short ? '' : blurb,accent:first(cue.accent,'#287ea5')}];
  });
}

function storySummary(cue, scene = cue) {
  // A sub-visual changes evidence only. An intentional new left summary belongs
  // on its audio cue / new sceneKey, not on a transient source-image label.
  let headlineLines = lines(cue.sceneHeadlineLines);
  if (!headlineLines.length) headlineLines = lines(cue.headlineLines);
  if (!headlineLines.length) headlineLines = lines(scene.sceneHeadlineLines);
  if (!headlineLines.length) headlineLines = [first(cue.sceneTitle, scene.sceneTitle, cue.topicBlurb, scene.topicBlurb, cue.label)].filter(Boolean);
  const source = Array.isArray(cue.sceneBlocks) && cue.sceneBlocks.length ? cue.sceneBlocks : scene.sceneBlocks;
  let blocks = Array.isArray(source) ? source.filter(item => item && text(item.body)).map(item => ({title:text(item.title),body:text(item.body)})) : [];
  if (!blocks.length) {
    const body = first(cue.topicBlurb, scene.topicBlurb, cue.sceneTitle, scene.sceneTitle, cue.label);
    const title = first(cue.topicShort, scene.topicShort);
    if (body && body !== headlineLines.join(' ')) blocks = [{title,body}];
  }
  return {headlineLines,blocks};
}

function overviewRows(count, height = 648) {
  const gap = count > 3 ? 12 : 14;
  const rowHeight = Math.min(162, Math.floor((height - 96 - Math.max(0,count-1)*gap) / Math.max(1,count)));
  return {top:96,gap,rowHeight,titleFontSize:count > 3 ? 30 : 36,bodyFontSize:count > 3 ? 32 : 40};
}

function activeVisualCue(cue, currentMs) {
  const index = (cue.visuals || []).findIndex(visual => currentMs >= visual.startMs && currentMs < visual.endMs);
  if (index < 0) return cue;
  const visual = cue.visuals[index], media = visual.media || {};
  const video = 'trimStartMs' in media;
  const key = visual.id !== undefined && visual.id !== null && String(visual.id) !== '' ? String(visual.id) : `${cue.id}-visual-${index}`;
  const marks = Array.isArray(visual.focusMarks) ? visual.focusMarks : Array.isArray(media.callouts) ? media.callouts :
    !video && cue.evidence?.asset === media.asset ? cue.focusMarks : [];
  return {...cue, visualKey:key, visualStartMs:visual.startMs,visualEndMs:visual.endMs,
    evidence:video ? undefined : media,videoMedia:video ? media : undefined,focusMarks:marks || []};
}

module.exports = {isStoryCue, chapterOverview, storySummary, overviewRows, activeVisualCue};
