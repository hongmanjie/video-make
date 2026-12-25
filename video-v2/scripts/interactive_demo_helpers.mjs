// Pure geometry and trace formatting. Only actual dispatched inputs become pointers.
export function dragPoints(rect, action) {
  if (action.fromPoint || action.toPoint) {
    const valid = p => Array.isArray(p) && p.length === 2 && p.every(v => Number.isFinite(v) && v >= 0 && v <= 1);
    if (!valid(action.fromPoint) || !valid(action.toPoint)) throw new Error('2D drag needs bounded fromPoint/toPoint.');
    return [action.fromPoint, action.toPoint].map(p => ({x:rect.x+rect.width*p[0], y:rect.y+rect.height*p[1]}));
  }
  if (![action.from, action.to].every(v => Number.isFinite(v) && v >= 0 && v <= 1)) throw new Error('Slider drag needs bounded from/to.');
  return [action.from, action.to].map(v => ({x:rect.x+8+(rect.width-16)*v, y:rect.y+rect.height/2}));
}

export function pointerAss(trace, crop, rasterScale, elapsedMs, firstFrameOffsetMs = 0) {
  const stamp = ms => {
    const cs = Math.max(0, Math.round(ms/10));
    return `${Math.floor(cs/360000)}:${String(Math.floor(cs/6000)%60).padStart(2,'0')}:${String(Math.floor(cs/100)%60).padStart(2,'0')}.${String(cs%100).padStart(2,'0')}`;
  };
  const header = `[Script Info]\nScriptType: v4.00+\nPlayResX: ${crop.width}\nPlayResY: ${crop.height}\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Pointer,Arial,32,&H00D78A26,&H00D78A26,&H00FFFFFF,&H80000000,0,0,0,0,100,100,0,0,1,1.5,0,7,0,0,0,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n`;
  let events = '';
  const point = event => [Math.round(event.x*rasterScale.x-crop.x), Math.round(event.y*rasterScale.y-crop.y)];
  const arrow = 'm 0 0 l 0 29 8 22 14 34 20 31 14 19 25 18 0 0';
  for (let i=0;i<trace.length;i++) {
    const e=trace[i], start=Math.max(0,e.atMs-firstFrameOffsetMs);
    const end=Math.min(elapsedMs, (trace[i+1]?.atMs ?? e.atMs+900)-firstFrameOffsetMs);
    const [x,y]=point(e);
    if (x<0 || y<0 || x>=crop.width || y>=crop.height || end<=start) continue;
    events += `Dialogue: 1,${stamp(start)},${stamp(end)},Pointer,,0,0,0,,{\\an7\\pos(${x},${y})\\p1}${arrow}\n`;
    if (e.type === 'mousePressed') {
      events += `Dialogue: 0,${stamp(start)},${stamp(Math.min(elapsedMs,start+420))},Pointer,,0,0,0,,{\\an7\\pos(${x-14},${y-14})\\1a&HDD&\\3c&H00D78A26&\\bord2\\fad(0,420)\\p1}m 28 14 b 28 22 22 28 14 28 6 28 0 22 0 14 0 6 6 0 14 0 22 0 28 6 28 14\n`;
    }
  }
  return header+events;
}
