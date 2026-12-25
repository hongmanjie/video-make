"""Timestamped diagnostic ASR on actual local chunks; does not approve audio."""
import sys,json,importlib.util,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
r=json.loads((ROOT/'runtime.paths.json').read_text(encoding='utf-8'))
sys.path.insert(0,r['alignmentRuntime']);sys.path.insert(0,str(Path(r['sharedAligner']).parent))
spec=importlib.util.spec_from_file_location('shared_asr',r['sharedAligner']);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
from faster_whisper import WhisperModel
parser=argparse.ArgumentParser();parser.add_argument('chunks',nargs='+');args=parser.parse_args()
model=WhisperModel(str(next(Path(r['whisperModelRoot']).glob('models--Systran--faster-whisper-small/snapshots/*'))),device='cpu',compute_type='int8')
ep=ROOT/'episodes/001-llm-generation';out=[]
for chunk in args.chunks:
    file=ep/'input/raw_voice_chunks'/(chunk+'.wav');text,words=a.transcribe(model,file)
    out.append({'chunkId':chunk,'file':str(file),'text':text,'words':words})
    print(chunk+': '+text,flush=True)
target=ep/'qa/voice-chunk-asr.json';target.parent.mkdir(exist_ok=True);target.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
