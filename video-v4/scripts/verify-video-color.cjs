// Explicit BT.709 limited-range output avoids washed-out light backgrounds.
const {spawnSync}=require('node:child_process');
const runtime=require('../runtime.paths.json');
function verifyVideoColor(file){
 const r=spawnSync(runtime.ffprobeExecutable,['-v','error','-select_streams','v:0','-show_entries','stream=pix_fmt,color_range,color_space,color_transfer,color_primaries','-of','json',file],{encoding:'utf8'});
 if(r.status!==0)throw new Error(r.stderr||'Unable to inspect video colour metadata');
 const s=JSON.parse(r.stdout).streams[0];
 if(!s||s.pix_fmt!=='yuv420p'||s.color_range!=='tv'||s.color_space!=='bt709'||s.color_transfer!=='bt709'||s.color_primaries!=='bt709')throw new Error('Video must be actual BT.709 limited-range YUV420P, not just tagged after a full-range encode: '+JSON.stringify(s));
 return s;
}
// Remotion 4.0.499 can lose primaries/transfer VUI when copying its
// pre-encoded H.264 stream. Pixels are already converted by colorSpace:bt709.
// Set matching bitstream metadata during the final mux, not on full-range input.
function videoColorOverride({type,args}){
 if(type!=='stitcher')return args;
 return [...args.slice(0,-1),'-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0',...args.slice(-1)];
}
module.exports={verifyVideoColor,videoColorOverride};
if(require.main===module)console.log(JSON.stringify(verifyVideoColor(process.argv[2]),null,2));
