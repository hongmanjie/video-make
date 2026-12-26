'use strict';
const fs=require('fs'),path=require('path'),{spawnSync}=require('child_process');
process.chdir(path.resolve(__dirname,'..'));
const actions={
  "episode:create": "--init",
  "production:status": "--status",
  "review:prepare": "--review",
  "narration:lock": "--lock",
  "narration:directions": "--directions",
  "motion:plan": "--inspect",
  "voiceover:generate": "--voice",
  "render:video": "",
  "render:covers": "--covers",
  "episode:package": "--approve",
  "timeline:build": "--check"
};
const legacy={
  "episode:create": [
    "scripts/run_python.ps1",
    "scripts/create_episode.py"
  ],
  "production:status": [
    "scripts/run_python.ps1",
    "scripts/production_status.py"
  ],
  "review:prepare": [
    "scripts/run_python.ps1",
    "scripts/media_review.py"
  ],
  "narration:lock": [
    "scripts/run_python.ps1",
    "scripts/lock_user_narration.py"
  ],
  "narration:directions": [
    "scripts/run_python.ps1",
    "scripts/tts_direction.py"
  ],
  "motion:plan": [
    "scripts/run_python.ps1",
    "scripts/studio_design.py"
  ],
  "voiceover:generate": [
    "scripts/generate_voiceover.ps1"
  ],
  "render:video": [
    "scripts/render_episode.ps1"
  ],
  "render:covers": [
    "scripts/render_covers.ps1"
  ],
  "episode:package": [
    "scripts/run_python.ps1",
    "scripts/package_episode.py"
  ],
  "timeline:build": [
    "scripts/run_python.ps1",
    "scripts/build_timeline.py"
  ]
};
const [command,...args]=process.argv.slice(2),at=args.indexOf('--date'),create=command==='episode:create';
if(!Object.hasOwn(actions,command))throw Error('未知命令');
const today=new Date().toLocaleDateString('sv-SE');
let id=at===-1&&create?today:at>=0?args[at+1]:'';
if(!/^\d{4}-\d{2}-\d{2}(-[1-9]\d*)?$/.test(id)||new Date(id.slice(0,10)).toISOString().slice(0,10)!==id.slice(0,10))throw Error('需要 --date YYYY-MM-DD 或 YYYY-MM-DD-N');
const other=args.filter((x,i)=>at<0||i!==at&&i!==at+1);
if(create&&other.includes('--next')){
 const date=id.slice(0,10);
 if(id!==date)throw Error('--next 请只给日期');
 const slots=[...fs.readdirSync('.'),...(fs.existsSync('episodes')?fs.readdirSync('episodes'):[])].filter(x=>x===date||x.startsWith(date+'-')&&/^[1-9]\d*$/.test(x.slice(11))).map(x=>Number(x.slice(11)||1));
 id=slots.length?date+'-'+(Math.max(...slots)+1):date;
}
function run(exe,argv){
 const r=spawnSync(exe,argv,{stdio:'inherit',windowsHide:true});
 if(r.error)throw r.error;process.exit(r.status??1)
}
if(fs.existsSync(id)||create&&(other.includes('--fish')||other.includes('longanhuan'))){
 if(fs.existsSync('episodes/'+id))throw Error('同期期号冲突，请核实两个目录');
 run('powershell.exe',['-NoProfile','-ExecutionPolicy','Bypass','-File',...legacy[command],'--date',id,...other.filter(x=>x!=='--next')])
}
const flags=other.filter(x=>!(create&&x==='--next')&&!(command==='production:status'&&x==='--summary'));
if(flags.some(x=>x!=='--upgrade-voice'||!['voiceover:generate','timeline:build','render:video'].includes(command)))throw Error('当前操作不支持参数 '+flags.join(' '));
if(create&&fs.existsSync('episodes/'+id))throw Error('期号已存在，请续做或用 --next');
if(!create&&command!=='production:status'&&!fs.existsSync('episodes/'+id))throw Error('未建期，请先用 episode:create');
run(process.execPath,['make.cjs','--episode',id,...[actions[command]].filter(Boolean),...flags]);
