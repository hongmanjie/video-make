"""Run isolated previews under the existing Remotion lock, without selecting an episode."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import time


@contextmanager
def lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        if stream.seek(0, 2) == 0:
            stream.write(b"0"); stream.flush()
        started = time.monotonic(); announced = False
        while True:
            try:
                stream.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() - started > 60:
                    raise RuntimeError("Remotion is busy. Resume this isolated preview after the current render, without switching its episode.")
                if not announced:
                    print("WAIT: preview queued; active episode unchanged.", flush=True); announced = True
                time.sleep(.25)
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--job", type=Path, required=True)
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    runtime = json.loads((root / "runtime.paths.json").read_text(encoding="utf-8-sig"))
    with lock(root.parent / ".cache/account-follow-preview.lock"), lock(root / ".cache/render-runtime.lock"):
        raise SystemExit(subprocess.run([runtime["nodeExecutable"], str(root / "scripts/render_follow_ending_preview.cjs"), str(args.job.resolve())], cwd=root).returncode)


if __name__ == "__main__":main()
