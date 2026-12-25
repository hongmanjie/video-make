"""Run the full project regression suite with the configured workflow Python."""
from pathlib import Path
import unittest


if __name__ == '__main__':
    suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent),pattern='test_*.py')
    result=unittest.TextTestRunner(verbosity=1).run(suite)
    raise SystemExit(0 if result.wasSuccessful() else 1)
