'use strict';
const fs=require('fs'),path=require('path'),cp=require('child_process'),assert=require('assert/strict');
process.chdir(path.resolve(__dirname,'..'));
const p=require('../lib/plan.cjs'),runtime=p.json('runtime.paths.json');
const issues=[];
function check(name,run){try{run()}catch(e){issues.push(name+' '+e.message)}}
for(const key of ['workflowPython','ttsPython','ttsConfig','alignmentRuntime','whisperModelRoot','chromeExecutable'])
 check(key,()=>assert(runtime[key]&&fs.existsSync(runtime[key]),'缺少本机路径'));
for(const file of ['wallpaper/background.js','shared/account-avatar.png','shared/follow-dingdong.wav','shared/topic-bgm-60s.wav','public/fonts/SmileySans-Oblique.woff2','references/voice/magic-voice-20261204/prompt-podcast-b.wav',...p.mapping.takes.map(x=>x.file),...p.mapping.rules.filter(x=>x.sound&&!p.mapping.takes.some(t=>t.id===x.sound)).map(x=>'fx/'+x.sound+'.wav'),'fx/reference-page-turn.wav','fx/opening-mouse-click.wav'])
 check(file,()=>assert(fs.statSync(file).size>0,'文件为空'));
const run=(cmd,args)=>cp.execFileSync(cmd,args,{windowsHide:true,encoding:'utf8'});
for(const tool of ['ffprobe','ffmpeg'])check(tool,()=>run(tool,['-version']));
check('配音参数与参考音',()=>console.log(run(runtime.workflowPython,['-B','-X','utf8','-c',`import sys,json
sys.path.insert(0,'scripts')
import podcast_take as take
rt=json.load(open('runtime.paths.json',encoding='utf-8-sig'))
print(take.settings(rt,take.LOCAL_PRESETS[-1])['preset'])`]).trim()));
check('工作流基线',()=>run(runtime.workflowPython,['-B','-X','utf8','scripts/workflow_integrity.py']));
check('动画参数',()=>{
 const catalog=p.json('animations.json');assert.equal(catalog.length,44);assert.equal(p.mapping.rules.length,44);
 for(const [i,x] of catalog.entries()){assert.equal(x.type,i+1);p.validate(x,['0.png','1.png','2.png','3.png'])}
});
check('标题数字与限定词',()=>{
 const inspect=title=>require('../lib/titles.cjs').titles({title,cover:'photo.jpg'},'预计 Puli 1.5 30B 模型为 6.9 GB','public/topic-marks').errors;
 assert.equal(inspect(['Puli 1.5','30B 预计 6.9 GB']).length,0);
 assert(inspect(['Puli 1.5','30B 预计 6.9 MB']).length);
 assert(inspect(['Puli 1.5','30B 仅 6.9 GB']).length)
});
if(issues.length){console.error(issues);process.exitCode=1}
else console.log('通过 · 44 种动画 / 标题 / 声音 / 运行环境 / 工作流基线');
