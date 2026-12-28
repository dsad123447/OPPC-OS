"""Exercise the task manager with synthetic Linux counters, without GTK or /proc."""
import os
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "source/desktop/usr/lib/lad"))
with patch.dict(os.environ, OPPC_TASKS_BACKEND="python"), patch.object(
    os, "sysconf", return_value=4096, create=True
):
    import processes


def sample(ticks, available):
    mem = dict(MemTotal=4096, MemAvailable=available, SwapTotal=0, SwapFree=0)
    return (ticks, ticks // 2), mem, 40


def rows(ticks, start=10):
    return [(7, "demo", start, ticks, 8.5, "R", 1000)]


with patch.object(processes, "system_sample", side_effect=[
    sample(100, 2048), sample(200, 3072), sample(300, 1024), sample(400, 2048)
]), patch.object(processes, "snapshot", side_effect=[
    rows(20), rows(30), rows(60), rows(100, start=11)
]):
    samples = processes.Samples()
    assert dict(samples.collect())[7, 10][2] == 0
    # A caller such as preview28.py can stop as soon as it finds its PID.
    assert any(key[0] == 7 for key, row in samples.collect())
    cpu = dict(samples.collect())[7, 10][2]
    assert cpu == 20.0, cpu
    assert list(samples.series) == [(0, 50.0), (50.0, 75.0)]
    assert dict(samples.collect())[7, 11][2] == 0
    assert samples.previous == {(7, 11): 100}

print("OK: interrupted refresh, CPU/RAM history, PID reuse")
