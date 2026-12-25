import {createRequire} from 'node:module';
const require = createRequire(import.meta.url);
const {fixed,phoneSafe} = require('../references/media-stage.json');
const inset = phoneSafe.feedSideCrop + require('../references/phone-crop-safety.json').edgeReservePx;

// Runs inside the page. Measure the actual matched words, not the enclosing article.
export function measureTarget(needle, offset, selector) {
  const root = selector ? document.querySelector(selector) : document.body;
  if (!root) return {found: false};
  const nodes = [];
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let text = "";
  while (walk.nextNode()) {
    const node = walk.currentNode;
    const el = node.parentElement;
    if (!el || !el.getClientRects().length || el.closest("script,style,noscript,template")
      || !el.checkVisibility({opacityProperty:true,visibilityProperty:true})) continue;
    nodes.push({node, at: text.length});
    text += node.data;
  }
  const at = text.indexOf(needle);
  if (at < 0) return {found: false};
  if (text.indexOf(needle, at+1)>=0) return {found:true, error:"目标重复，请加 --target-selector 选正文，或给更长的原文。"};
  const range = document.createRange();
  const ctx = document.createElement("canvas").getContext("2d");
  const heights = [];
  for (const {node,at: left} of nodes) {
    const right = left+node.length;
    if (right<=at || left>=at+needle.length) continue;
    if (left<=at) range.setStart(node,at-left);
    if (right>=at+needle.length) range.setEnd(node,at+needle.length-left);
    const style = getComputedStyle(node.parentElement);
    ctx.font = style.fontWeight+" "+style.fontSize+" "+style.fontFamily;
    const part = node.data.slice(Math.max(0,at-left),at+needle.length-left);
    if (!part.trim()) continue;
    const box = ctx.measureText(part);
    heights.push(box.actualBoundingBoxAscent+box.actualBoundingBoxDescent);
  }
  const r = range.getBoundingClientRect();
  if (!r.width || !r.height || !heights.length) return {found:false};
  const absoluteTop = r.top+scrollY;
  const maxY = Math.max(0,document.scrollingElement.scrollHeight-innerHeight);
  const targetY = Math.round(Math.min(maxY,Math.max(0,absoluteTop-offset)));
  const visible = [...range.getClientRects()].filter(b=>b.width>0).every(b=>
    [.08,.5,.92].every(f=>{
      const el = document.elementFromPoint(b.x+b.width*f,b.y+b.height/2);
      return el && (el===range.startContainer.parentElement || range.intersectsNode(el));
    }));
  return {found:true,absoluteTop,targetY,maxY,visible,text:needle,
    glyphCss:Math.min(...heights), x:r.x, y:r.y, width:r.width, height:r.height};
}

export function planScroll(info, {width,height,clipX,clipWidth,frameCount,frameRate,start,click}) {
  if (info.error) throw Error(info.error);
  const scale = Math.min((fixed.width-2*inset)/clipWidth,fixed.height/height);
  const glyph = info.glyphCss * scale;
  if (!Number.isFinite(glyph) || glyph<30)
    throw Error(`网页关键字预计只有 ${glyph.toFixed(1)}px。减小 CSS 视窗宽和高，优先 --width 336 --height 252，或换正文截图。提高 DPR 无法放大字。`);
  const left=(fixed.width-clipWidth*scale)/2+(info.x-clipX)*scale;
  const top=info.absoluteTop-info.targetY;
  if (left<inset+6 || left+info.width*scale>fixed.width-inset-6 || top<0 || top+info.height>height)
    throw Error("手机窄窗会裁掉目标。改 --target-offset、正文列或减小阅读范围。");
  const beginFrame = Math.round(.42*frameRate);
  const after = click ? Math.ceil(.88*(frameCount-1)) : frameCount;
  const settledFrame = after-Math.max(Math.ceil(1.15*frameRate), Math.round(frameCount*.25));
  const travel = settledFrame-beginFrame;
  if (frameRate!==30 || travel<18 || !Number.isFinite(scale) || width<=0)
    throw Error("网页使用 30fps，至少保留起停和 18 帧移动，建议 3–7 秒。");
  // Cubic smoothstep peak speed is 1.5 times average. Limit travel in output pixels.
  const maxDistance = Math.floor(12*travel/scale);
  const startY = start ?? Math.max(0,info.targetY-maxDistance);
  if (!Number.isInteger(startY) || startY<0 || startY>info.maxY || Math.abs(startY-info.targetY)>maxDistance)
    throw Error("起点太远或越界，去掉 --start-y 自动从目标附近开始，或加长时长。");
  if (Math.abs(startY-info.targetY)*scale<48)
    throw Error("此处无需滚动，使用原页静图或选择确实需要滚动的下一段。");
  return {version:1,startY,beginFrame,settledFrame,scale,glyphCss:info.glyphCss,
    glyphPx:glyph,target:{x:info.x-clipX,y:top,width:info.width,height:info.height}};
}
