"""Keep the shared timestamped aligner; adapt only v4's non-date folder names."""
from pathlib import Path
import importlib.util,json,re,sys

ROOT=Path(__file__).resolve().parents[1]

def resolve_course_episode(value,date=None):
    if not value or date:raise ValueError('v4 alignment requires explicit --episode-dir; date selection is not supported')
    path=Path(value).resolve()
    path.relative_to((ROOT/'episodes').resolve())
    if path.parent!=(ROOT/'episodes').resolve() or not re.fullmatch(r'[a-z0-9][a-z0-9-]{1,70}',path.name):raise ValueError('Select one v4 episode directory')
    if not path.is_dir():raise FileNotFoundError(path)
    return path

def main():
    runtime=json.loads((ROOT/'runtime.paths.json').read_text(encoding='utf-8'))
    shared=Path(runtime['sharedAligner'])
    sys.path.insert(0,str(shared.parent))
    spec=importlib.util.spec_from_file_location('v4_shared_timestamp_aligner',shared)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    # The original date resolver is a project naming convention. Replace that
    # one adapter point with strict v4 containment, leaving all ASR, reference,
    # hash and boundary checks in the shared implementation intact.
    module.resolve_episode_dir=resolve_course_episode
    module.main()

if __name__=='__main__':main()
