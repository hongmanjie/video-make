"""A local Canvas2D scene on the same deterministic frame clock as other v5 shots."""
from pathlib import Path
from PIL import Image
import atexit
import json
import os
import subprocess


class CanvasScene:
    def __init__(self, source, size, events=None):
        self.source = Path(source).resolve()
        self.size = size
        self.events = events or {}
        self.worker = None

    def start(self):
        studio = Path(__file__).resolve().parent
        env = os.environ.copy()
        lib = studio.parents[1] / 'tools' / 'video-v5-illustration' / 'node_modules'
        env['NODE_PATH'] = os.pathsep.join(filter(None, [str(lib), env.get('NODE_PATH')]))
        self.worker = subprocess.Popen(
            ['node', str(studio / 'canvas-frame.cjs'), str(self.source)],
            env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        atexit.register(self.close)
        self.send({'size': self.size, 'events': self.events})

    def close(self):
        if self.worker is None:
            return
        worker, self.worker = self.worker, None
        atexit.unregister(self.close)
        try:
            worker.stdin.close()
            worker.wait(timeout=4)
        except (BrokenPipeError, subprocess.TimeoutExpired):
            worker.kill()
            worker.wait()
        finally:
            worker.stdout.close()

    def send(self, data):
        self.worker.stdin.write((json.dumps(data, allow_nan=False)+'\n').encode('utf8'))
        self.worker.stdin.flush()

    def frame(self, t):
        if self.worker is None:
            self.start()
        self.send(t)
        n = self.size[0] * self.size[1] * 4
        raw = self.worker.stdout.read(n)
        if len(raw) != n:
            self.close()
            raise RuntimeError(f'{self.source.name} 在 {t:.3f} 秒未返回完整画面，请检查 Node 和 @napi-rs/canvas。')
        return Image.frombytes('RGBA', self.size, raw).convert('RGB')
