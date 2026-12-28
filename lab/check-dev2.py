"""Run each offline regression suite in a fresh process. No installation required."""
from pathlib import Path
import os, subprocess as sp, sys

repo = Path(__file__).resolve().parents[1]
suites = sorted((repo / "lab").glob("qa-*-dev2.py"))
if not suites or not __debug__:
    sys.exit("Run the full test directory without -O")
env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
failed = []
for suite in suites:
    try:
        r = sp.run([sys.executable, "-B", str(suite)], cwd=repo, env=env,
                   stdout=sp.PIPE, stderr=sp.STDOUT, timeout=90)
        if not r.returncode:
            print("PASS", suite.stem, flush=True)
            continue
        print(r.stdout.decode(errors="replace")[-1400:])
    except sp.TimeoutExpired:
        print("Timeout:", suite.name)
    failed.append(suite.name)
print("SUITES", len(suites)-len(failed), "/", len(suites), "FAILED", failed)
sys.exit(bool(failed))
