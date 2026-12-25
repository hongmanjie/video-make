const {spawnSync}=require('node:child_process');
const path=require('node:path');
const runtime=require('../runtime.paths.json');
const result=spawnSync(runtime.workflowPython,[path.join(__dirname,'workflow.py'),...process.argv.slice(2)],{stdio:'inherit'});
if(result.error)throw result.error;
process.exitCode=result.status??1;
