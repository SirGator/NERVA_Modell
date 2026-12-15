"""Run very dense exploratory graphs in isolated processes with longer wall budget."""

import resource
import subprocess
import time

from neural_scaling import runner as lab

TIMEOUT = 360


def execute(binary, job):
    # This function is the sole child of a fresh worker. RUSAGE_CHILDREN includes that binary only.
    import json

    started = time.monotonic()
    try:
        p = subprocess.run(
            ["bash", "-c", 'ulimit -c 0; ulimit -v 2097152; exec "$1"', "lr81", binary],
            input=lab.encode(job),
            capture_output=True,
            check=False,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        p = None
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    cost = {
        "wall_us": round((time.monotonic() - started) * 1e6),
        "cpu_us": round((used.ru_utime + used.ru_stime) * 1e6),
        "peak_kib": used.ru_maxrss,
        "exit": p.returncode if p else -9,
    }
    if p is None:
        return None, dict(cost, reason="timeout")
    if p.returncode:
        return None, dict(cost, reason="native", stderr=p.stderr[:1024].decode(errors="replace"))
    return json.loads(p.stdout), cost
