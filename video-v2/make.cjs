'use strict';
process.chdir(__dirname);
const fs=require('fs'),proc=require('child_process'),path=require('path'),planner=require('./lib/plan.cjs');
const opts=process.argv.slice(2),test=opts.includes('--test')||opts.includes('--gallery'),episode=opts.includes('--episode')?opts[opts.indexOf('--episode')+1]:'';
if(opts.includes('--episode')&&(!episode||!/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$/.test(episode)))throw Error('期号使用数字、字母、短横线或下划线');
if(test&&opts.includes('--episode'))throw Error('测试与正式期号分开运行');
if(!test&&!episode)throw Error('请提供 --episode 完整期号，例如 2026-12-26-1');
const home=test?'tests':episode?'episodes/'+episode:'.';
process.env.VIDEO_V2_HOME=home;
if(!test&&/^\d{4}-\d\d-\d\d/.test(episode)&&fs.existsSync(episode))throw Error('已有旧版同期期号，使用 pnpm 入口续做或换新期号');
if(opts.includes('--status')||opts.includes('--review')){console.log(require('./lib/episode.cjs').status(home,opts.includes('--review')));return}
fs.mkdirSync('work',{recursive:true});

if(!test&&!opts.includes('--init')&&!fs.existsSync(home))throw Error('请先用 --init 建期');
for(const folder of ['work','output','input','qa'])fs.mkdirSync(home+'/'+folder,{recursive:true});
const work=home+'/work',qa=home+'/qa',input=home+'/input',runtime=planner.json('runtime.paths.json');
function launch(exe,args){let r=proc.spawnSync(exe,args,{stdio:'inherit',windowsHide:true});if(r.error)throw r.error;if(r.status!==0)process.exit(r.status||1)}
if(opts.includes('--init')){console.log(path.resolve(input));return}
if(test)require('./lib/sample.cjs')();
if(!test&&fs.existsSync('../.migrations/video-v2-workflow/approved.json'))launch(runtime.workflowPython,['-B','-X','utf8','scripts/workflow_integrity.py']);
if(!test)require('./lib/episode.cjs').lock(home);
if(opts.includes('--lock')){console.log(qa+'/locked-script.json');return}
if(opts.includes('--directions')){
 const plan={prompt:path.resolve('references/voice/magic-voice-20261204/prompt-podcast-b.wav'),directions:[]};
 planner.write(qa+'/directions.json',plan);console.log(plan);
 opts.push('--voice-status')
}
if(opts.includes('--approve')){require('./lib/delivery.cjs').approve(home);return}
if(opts.includes('--voice-status')){launch(runtime.workflowPython,['-B','-X','utf8','scripts/voice.py','--voice-status']);return}

if(opts.includes('--inspect')){require('./lib/inspect.cjs')(home).catch(e=>{console.error(e);process.exitCode=1});return}
if(opts.includes('--gallery')){run(null);return}
let ctx=planner.prepare(home);
if(ctx.audit.errors.length&&!opts.includes('--voice')&&!opts.includes('--check'))throw Error(ctx.audit.errors.join('\n'));
if(opts.includes('--covers')){
 require('./lib/cover.cjs').render(ctx.plan,input,qa+'/preview-wide.png',qa+'/preview-tall.png').then(x=>console.log(x,path.resolve(qa)));return
}
if(opts.includes('--validate')){console.log('OK',ctx.plan.shots.length,'shots',ctx.unused);return}
launch(runtime.workflowPython,['-B','-X','utf8','-u','scripts/voice.py',...(test?['--test']:[]),...(opts.includes('--upgrade-voice')?['--upgrade-voice']:[])]);
let folder=work+'/'+planner.json(work+'/current.json').folder;
let voice=folder+'/voice.mp3',align=planner.json(folder+'/alignment.json');
let duration=+proc.execFileSync('ffprobe',['-v','error','-show_entries','format=duration','-of','csv=p=0',voice],{windowsHide:true});
// Python offsets count Unicode code points. JavaScript also indexes the second half of a surrogate pair.
if(align.ms.length!==ctx.raw.length)align.ms=[...ctx.raw].flatMap((c,i)=>Array(c.length).fill(align.ms[i]));
let project=planner.timeline(ctx,align,duration);
project.errors.push(...require('./lib/delivery.cjs').checkVoice(folder,align,voice));
planner.write(qa+'/timeline.json',project);
if(opts.includes('--voice')){console.log(voice);return}
if(project.errors.length&&!opts.includes('--check'))throw Error(project.errors.join('\n'));
run(project);
function run(project){
const lr=require('module').createRequire(__dirname+'/lib/list.cjs');
const src=['base','intro','story','flip','logic','agents','space','round2','wave','extra','scenes','output','studio'].map(f=>fs.readFileSync('lib/'+f+'.js','utf8')).join('\n');
new Function('require','planner','project','paths','opts',src)(lr,planner,project,{home,work,qa,input,voice:project?voice:null,folder:project?folder:null},opts)
}
