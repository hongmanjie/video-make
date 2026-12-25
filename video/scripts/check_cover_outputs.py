"""Validate the actual output cover bytes without synthesizing or rendering media."""
import argparse, json
from datetime import datetime
from episode_paths import PROJECT_DIR, validate_date
from cover_layout import validate_cover_outputs

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--date',required=True)
    args=parser.parse_args(); episode=PROJECT_DIR/validate_date(args.date)
    errors,facts=validate_cover_outputs(episode)
    payload={'version':1,'status':'failed' if errors else 'passed','checkedAt':datetime.now().astimezone().isoformat(),'errors':errors,'facts':facts}
    output=episode/'qa/cover-dimensions.json'; output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(payload,ensure_ascii=False))
    if errors: raise SystemExit(1)
if __name__=='__main__': main()
