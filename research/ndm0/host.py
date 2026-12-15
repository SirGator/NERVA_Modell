"""One CPU process per developmental history, with wall, memory and exit accounting."""

import json
import os
import platform
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryFile

from neural_scaling import runner as lab
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"
BIN = LAB / "target/release/examples/ndm0"
HOST = LAB / "examples/ndm0.rs"
ADDRESS_MIB = 2048


def metadata(workers, limit):
    sources = [
        Path(__file__).resolve(),
        HERE / "study.py",
        HERE / "PLAN.md",
        HOST,
        LAB / "temporal_access/study.py",
        LAB / "neural_scaling/runner.py",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
        *(LAB / "examples/ndm0").rglob("*.rs"),
    ]
    return {
        "commits": {
            r: subprocess.check_output(
                ["git", "-C", CORE.parent / r, "rev-parse", "HEAD"], text=True
            ).strip()
            for r in lab.REPOS
        },
        "source": {str(f.relative_to(CORE.parent)): checksum(f) for f in sources},
        "version": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "binary": checksum(BIN),
        "backend": "CPU",
        "python": platform.python_version(),
        "build": "cargo build --offline --locked --release --example ndm0",
        "workers": workers,
        "wall_limit_s": limit,
        "address_limit_mib": ADDRESS_MIB,
    }


def execute(job, limit, binary=BIN):
    """Use wait4 so concurrent trials cannot be billed to one another."""
    with TemporaryFile() as inp, TemporaryFile() as out, TemporaryFile() as err:
        inp.write(lab.encode(job) + b"\n")
        inp.seek(0)
        t = time.monotonic()
        child = subprocess.Popen(
            [
                "bash",
                "-c",
                'ulimit -c 0; ulimit -v "$2"; exec "$1"',
                "ndm0",
                binary,
                str(ADDRESS_MIB * 1024),
            ],
            stdin=inp,
            stdout=out,
            stderr=err,
        )
        expired = False
        while True:
            pid, status, usage = os.wait4(child.pid, os.WNOHANG)
            if pid:
                break
            if not expired and time.monotonic() - t > limit:
                expired = True
                child.kill()
            time.sleep(0.005)
        child.returncode = os.waitstatus_to_exitcode(status)
        cost = {
            "wall_us": round((time.monotonic() - t) * 1e6),
            "cpu_us": round((usage.ru_utime + usage.ru_stime) * 1e6),
            "peak_kib": usage.ru_maxrss,
            "exit": child.returncode,
        }
        if child.returncode:
            err.seek(0)
            problem = err.read(1024).decode(errors="replace")
            return None, dict(
                cost,
                reason="timeout" if expired else "memory" if "allocation" in problem else "native",
                stderr=problem,
            )
        out.seek(0)
        try:
            return json.load(out), cost
        except ValueError as exc:
            return None, dict(cost, reason="invalid_json", error=repr(exc))


def run(folder, spec, limit):
    name, job = spec
    try:
        result, usage = execute(job, limit)
        record = {"job": job, "result": result, "output_sha": lab.digest(result), "cost": usage}
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        usage = {"reason": "host", "error": repr(exc)}
        record = {"job": job, "cost": usage}
    lab.save(folder / (name + ".json.gz"), record)
    print(name, usage, flush=True)
    return name, usage
