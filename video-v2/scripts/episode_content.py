"""Load episode configuration with normal Python file semantics on every path."""
from pathlib import Path
import runpy


def load_namespace(path):
    return runpy.run_path(str(Path(path).resolve()), run_name="episode_content")
