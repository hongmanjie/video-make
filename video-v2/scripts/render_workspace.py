"""Serialize shared Remotion selection/bundling across different episode folders."""
from contextlib import contextmanager
import time
from voiceover_pipeline import exclusive_run


@contextmanager
def shared_render_lock(root, timeout=1800):
    started = time.monotonic()
    announced = False
    while True:
        guard = exclusive_run(root/'.cache/render-runtime.lock')
        try:
            guard.__enter__()
            break
        except RuntimeError:
            if time.monotonic()-started >= timeout:
                raise RuntimeError('The shared Remotion render is still busy; resume this episode after it finishes.')
            if not announced:
                print('WAIT: another episode is using Remotion; queued without changing its active selection.', flush=True)
                announced = True
            time.sleep(.25)
    try:
        yield
    finally:
        guard.__exit__(None,None,None)
