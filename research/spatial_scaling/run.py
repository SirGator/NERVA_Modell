"""Generate the fixed LR-0076 matrix from PLAN.md, preserving each execution."""
import argparse
import concurrent.futures
import gzip
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
EXE = LAB / "target/release/examples/spatial_scaling"
SEEDS = range(7601, 7607)
SOURCES = range(7611, 7614)


def plans():
    for n, degree, mixed in itertools.product((256, 512, 1024), (8, 16), (False, True)):
        cases = [("V", "flat")]
        if n > 256:
            cases.extend((g, "flat") for g in ("D", "speed", "decay"))
            if degree == 16:
                cases.extend(("D", b) for b in ("left", "right"))
        for (geometry, birth), seed in itertools.product(cases, SEEDS):
            yield dict(n=n, degree=degree, mixed=mixed, geometry=geometry, birth=birth, seed=seed)


def name(p):
    topology = "mixed" if p["mixed"] else "near"
    return f"{p['n']}-{p['degree']}-{topology}-{p['geometry']}-{p['birth']}-{p['seed']}"


def digest(b):
    return hashlib.sha256(b).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


def execute(folder, p):
    log = dict(plan=p)
    with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        inp.write(json.dumps(p).encode())
        inp.seek(0)
        start = time.monotonic()
        # One native process per graph. wait4 measures this process alone
        # rather than a running maximum across unrelated graph sizes.
        with subprocess.Popen([folder / "spatial_scaling"], stdin=inp, stdout=out, stderr=err) as child:
            _, code, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(code)
        log.update(wall_s=time.monotonic() - start, cpu_s=usage.ru_utime + usage.ru_stime,
                   peak_kib=usage.ru_maxrss, status=child.returncode)
        err.seek(0)
        log["error"] = err.read().decode(errors="replace")
        out.seek(0)
        raw = out.read()
        log["sha256"] = digest(raw)
    (folder / f"{name(p)}.json.gz").write_bytes(gzip.compress(raw, compresslevel=2, mtime=0))
    write(folder / f"{name(p)}.log", log)
    return log


def manifest(folder, workers):
    def command(*args):
        return subprocess.check_output(args, text=True).strip()

    repos = {repo: command("git", "-C", LAB.parents[1] / repo, "rev-parse", "HEAD")
             for repo in ["NERVA", "NERVA_Modell", "NERVA_Math"]}
    # The framework and research program can be in an uncommitted migration.
    # Identify the actual inputs independently of those base revisions.
    core = LAB.parents[1] / "NERVA"
    files = [LAB / "Cargo.lock", LAB / "Cargo.toml", LAB / "examples/spatial_scaling.rs",
             HERE / "PLAN.md", HERE / "run.py", core / "Cargo.toml", *sorted((core / "src").rglob("*.rs"))]
    sources = {str(f.relative_to(LAB.parents[1])): digest(f.read_bytes()) for f in files}
    shutil.copy2(EXE, folder / "spatial_scaling")
    write(folder / "manifest.json", dict(
        base=repos, source_sha256=sources, binary_sha256=digest((folder / "spatial_scaling").read_bytes()),
        rust=command("rustc", "-Vv"), python=platform.python_version(), workers=workers, plans=list(plans()),
        build="cargo build --offline --locked --release --example spatial_scaling --jobs 3",
        backend="CpuCompute", window_us=12000, gaps_us=[600, 750], sources=list(SOURCES),
        plasticity=False, receptor=False, state="fork from initial graph for every window",
    ))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 7))
    args = parser.parse_args()
    folder = args.folder.resolve()
    folder.mkdir(parents=True)
    manifest(folder, args.workers)
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        jobs = [pool.submit(execute, folder, p) for p in plans()]
        logs = [job.result() for job in jobs]
    write(folder / "executions.json", logs)
    if any(log["status"] for log in logs):
        raise SystemExit("Native failures recorded in executions.json")
    print(f"{len(logs)} graphs completed in {folder}")


if __name__ == "__main__":
    main()
