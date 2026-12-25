"""Serialize heavy audio stages with the shared GPT-SoVITS/WebUI worker."""
from contextlib import contextmanager
import importlib.util
import json
from pathlib import Path

@contextmanager
def gpu_stage(runtime, label):
    config_path = runtime.get('ttsConfig')
    if not config_path:
        yield
        return
    path = Path(config_path)
    cfg = json.loads(path.read_text(encoding='utf-8'))
    cfg['configPath'] = str(path)
    helper = path.with_name('common.py')
    spec = importlib.util.spec_from_file_location('_shared_gsv_gpu_queue', helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with module.gpu_slot(cfg, label):
        yield

def prepare_acronym_flow(source, cache_dir, runtime):
    config_path=runtime.get('ttsConfig') or runtime.get('sharedConfig')
    if not config_path:return Path(source),None
    helper=Path(config_path).with_name('acronym_flow.py')
    spec=importlib.util.spec_from_file_location('_shared_acronym_flow',helper)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.prepare(source,cache_dir,config_path)


def validate_locked_parameters(runtime, preset, *, reference=None, profile=None, content=None):
    config_path=runtime.get('ttsConfig') or runtime.get('sharedConfig')
    if not config_path:raise ValueError('Approved shared TTS configuration is required')
    helper=Path(config_path).with_name('parameter_policy.py')
    spec=importlib.util.spec_from_file_location('_approved_tts_parameters',helper)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.validate(config_path,preset,reference=reference,profile=profile,content=content)
