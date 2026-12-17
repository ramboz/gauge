import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "test" / "fixtures" / "pegboard"


def run_gauge(*args, env=None, cwd=None):
    """Run the CLI as a user would: `python -m gauge …` from the repo root."""
    e = dict(os.environ)
    e["PYTHONPATH"] = str(ROOT) + os.pathsep + e.get("PYTHONPATH", "")
    e.update(env or {})
    return subprocess.run([sys.executable, "-m", "gauge", *args], cwd=cwd or ROOT, env=e,
                          capture_output=True, text=True)
