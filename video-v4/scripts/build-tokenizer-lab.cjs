const fs = require('node:fs');
const path = require('node:path');
const ts = require('typescript');
const data = require('../src/landscape/tokenizer-data.json');

const root = path.resolve(__dirname, '..');
const directory = path.join(root, 'episodes/002-tokenization/output/visual-preview');
function compileSceneModule(name) {
  const source = fs.readFileSync(path.join(root, 'src/landscape', name + '.ts'), 'utf8');
  return ts.transpileModule(source, {
    compilerOptions: {target: ts.ScriptTarget.ES2018, module: ts.ModuleKind.CommonJS},
  }).outputText;
}

const motionCode = compileSceneModule('mechanism-motion');
const sceneCode = compileSceneModule('tokenizer-scene');

const html = `<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>词元切分实验</title>
<style>
@font-face{font-family:V4Noto;src:url("../../../../public/fonts/NotoSansSC-VF.ttf");font-weight:100 900}
*{box-sizing:border-box}
body{margin:0;color:#182d35;background:#efe9dc;font:16px V4Noto,system-ui,sans-serif}
main{max-width:1410px;margin:auto;padding:24px clamp(16px,4vw,54px)}
h1{margin:0 0 17px;font-size:clamp(26px,4vw,46px);letter-spacing:.02em}
.actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
button{font:inherit;font-weight:700;border:1px solid #adbdb2;border-radius:10px;background:#fffdf7;color:inherit;padding:8px 14px;cursor:pointer}
button[aria-pressed="true"],#play{background:#12685e;color:#fff;border-color:#12685e}
button:focus-visible,input:focus-visible{outline:3px solid #335b81;outline-offset:3px}
.stage{overflow:auto;margin:14px -10px 0}
svg{display:block;width:100%;min-width:710px}
.seek{display:flex;gap:12px;align-items:center;margin-top:2px;color:#405257}
input{accent-color:#12685e;flex:1;min-width:48px}
output{font:16px Consolas,monospace;min-width:11ch;text-align:right}
</style></head>
<body><main>
<h1>词元切分实验</h1>
<div class="actions" aria-label="实验控制">
<button id="play" type="button">播放</button>
<button id="compare" type="button">对比规则</button>
<button id="decode" type="button">拼回文字</button>
<button id="compact" type="button">原式</button>
<button id="spaces" type="button">加上空格</button>
</div>
<div class="stage"><svg id="scene" viewBox="0 0 1800 700" role="img" aria-label="词元切分与还原演示"></svg></div>
<div class="seek"><label for="time">进度</label><input id="time" type="range" min="0" max="25" step="0.01"><output id="clock" for="time"></output></div>
</main>
<script>
const motion = (() => {
  const exports = {};
  ${motionCode}
  return exports;
})();
const engine = (() => {
  const exports = {};
  const require = name => {
    if (name === './mechanism-motion') return motion;
    throw new Error('Unbundled scene dependency: ' + name);
  };
  ${sceneCode}
  return exports;
})();
const data = ${JSON.stringify(data).replace(/</g, '\\u003c')};
const {tokenizerPreviewSvg, tokenizerPreviewDuration} = engine;
const scene = document.getElementById('scene');
const slider = document.getElementById('time');
const clock = document.getElementById('clock');
const play = document.getElementById('play');
const stops = {compare:7.7, decode:15.8, compact:18, spaces:23.7};
let time = stops.compare;
let start = null;
let animation = 0;

function draw(value) {
  time = Math.min(tokenizerPreviewDuration, Math.max(0, value));
  scene.innerHTML = tokenizerPreviewSvg(data, time);
  slider.value = time;
  clock.value = time.toFixed(1) + ' / ' + tokenizerPreviewDuration + ' 秒';
  for (const [id, stop] of Object.entries(stops))
    document.getElementById(id).setAttribute('aria-pressed', String(!animation && Math.abs(time - stop) < .01));
}

function pause() {
  cancelAnimationFrame(animation);
  animation = 0;
  start = null;
  play.textContent = '播放';
}

function tick(now) {
  start ??= now - time * 1000;
  const next = (now - start) / 1000;
  if (next >= tokenizerPreviewDuration) pause();
  draw(next);
  if (start !== null) animation = requestAnimationFrame(tick);
}

play.addEventListener('click', () => {
  if (animation) {
    pause();
    draw(time);
  } else {
    time = Object.values(stops).includes(time) || time >= tokenizerPreviewDuration ? 0 : time;
    play.textContent = '暂停';
    animation = requestAnimationFrame(tick);
  }
});
slider.addEventListener('input', () => {
  pause();
  draw(Number(slider.value));
});
for (const [id, stop] of Object.entries(stops)) {
  document.getElementById(id).addEventListener('click', () => {
    pause();
    draw(stop);
  });
}
draw(time);
</script></body></html>
`;

fs.mkdirSync(directory, {recursive: true});
const output = path.join(directory, 'tokenizer-lab.html');
fs.writeFileSync(output, html);
console.log(output);
