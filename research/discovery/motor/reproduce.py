"""Reproduce the published studies in fresh processes and a temporary directory."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SEEDS = ("631100", "731100", "831100")


def run_command(module, *args):
    subprocess.run([sys.executable, "-m", "discovery.motor." + module, *args], check=True,
                   cwd=ROOT.parents[1], stdout=subprocess.DEVNULL)
    print("finished", module, flush=True)


def parallel(commands):
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(run_command, *command) for command in commands]
        for job in jobs:
            job.result()


def manifest(folder):
    files = sorted(folder.glob("*.json")) + sorted(folder.glob("*.jsonl"))
    text = "".join(hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name + "\n" for f in files)
    (folder / "SHA256SUMS").write_text(text)


def compare(root, pattern):
    actual = {f.relative_to(root) for f in root.rglob(pattern)}
    expected = {f.relative_to(ROOT) for f in ROOT.rglob(pattern)}
    if not expected or actual != expected:
        raise ValueError(f"{pattern}: files differ {actual ^ expected}")
    for path in sorted(expected):
        if (root / path).read_bytes() != (ROOT / path).read_bytes():
            raise ValueError(f"{path} differs")
    print("identical", len(actual), pattern, flush=True)


def run(root):
    frozen, recurrent, capacity = (root / folder for folder in ("frozen", "recurrent", "capacity"))
    for folder in (frozen, recurrent, capacity):
        folder.mkdir()
    projection = frozen / "projection.json"
    run_command("rehearse", projection)
    parallel([("act", frozen), ("recur", projection, recurrent),
              *(("sweep", projection, capacity / seed, seed) for seed in SEEDS)])
    parallel([("baseline", frozen), ("baseline", recurrent / "replication", "--replication")])
    for folder in (frozen, recurrent / "original", recurrent / "replication"):
        manifest(folder)
    compare(root, "*.json")
    compare(root, "*.jsonl")
    compare(root, "SHA256SUMS")
    parallel([("evaluate", frozen), ("verify", root),
              *(("analyze", root, seed) for seed in SEEDS)])
    compare(root, "*.csv")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as output:
        run(Path(output))
