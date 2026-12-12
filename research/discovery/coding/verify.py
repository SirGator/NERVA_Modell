"""One-way independent execution of frozen modules against all contiguous windows."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile

from .agent import load
from .compiler import source

EDGES = [[], [-1], [0], [1], [-9, -4, -7], [5, -8, 5], [0] * 100, [7] * 100,
         [-12] * 100, [2**80, -(2**100), 2**90], [4, -2, 4, -9, 6], [1, -1] * 50]


def snapshot(root):
    manifest = (root / "SHA256SUMS").read_bytes()
    actual = sorted(path for path in root.glob("task_*/*") if path.is_file())
    listing = "".join(sha256(path.read_bytes()).hexdigest() + "  " + str(path.relative_to(root)) + "\n"
                      for path in actual)
    if manifest != listing.encode():
        raise ValueError("frozen project changed")
    return sha256(manifest).hexdigest()


def reference(xs):
    if not xs:
        return [None] * 5
    sums = [0]
    for x in xs:
        sums.append(sums[-1] + x)
    suffixes = [sums[-1] - left for left in sums[:-1]]
    intervals = [right - sums[i] for j, right in enumerate(sums) for i in range(j)]
    high, low = max(intervals), min(intervals)
    return [max(suffixes), min(suffixes), high, low, high - low]


def examples(seed):
    rng = random.Random(int(seed, 16))
    return dict(boundaries=EDGES,
                exhaustive=[list(t) for n in range(1, 8) for t in product((-2, 0, 3), repeat=n)],
                unseen=[[rng.randint(-1000, 1000) for _ in range(rng.randint(8, 128))]
                        for _ in range(512)])


def run_module(path, cases):
    # Load the actual solution.py in a new interpreter without the project.
    runner = """import json, runpy, sys
solve = runpy.run_path(sys.argv[1])["solve"]
print(json.dumps([solve(values) for values in json.load(sys.stdin)]))
"""
    with tempfile.TemporaryDirectory() as temp:
        file = Path(temp) / "solution.py"
        file.write_bytes(path.read_bytes())
        proc = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", runner, file],
                              input=json.dumps(cases), cwd=temp, text=True, timeout=30,
                              check=True, capture_output=True)
    return json.loads(proc.stdout)


def evaluate(root):
    seed = snapshot(root)
    space, _ = load(root)
    inputs = examples(seed)
    answers = {k: list(zip(*map(reference, v), strict=True)) for k, v in inputs.items()}
    files = sorted(root.glob("task_*/solution.py"))
    if len(files) != 5:
        raise ValueError("expected five generated modules")
    results = []
    for i, path in enumerate(files):
        if source(space.known[-5+i], space.tests) != path.read_text():
            raise ValueError("module not recovered from neural state")
        record = json.loads((path.parent / "memory.json").read_text())
        old = {tuple(r["input"]) for r in record["records"]}
        if old.intersection(map(tuple, inputs["unseen"])):
            raise ValueError("transfer data overlap")
        scores = {}
        for label, cases in inputs.items():
            expected = answers[label][i]
            returned = run_module(path, cases)
            errors = [(xs, pred, obs) for xs, pred, obs in zip(cases, returned, expected, strict=True)
                      if type(pred) is not type(obs) or pred != obs]
            scores[label] = dict(total=len(cases), correct=len(cases) - len(errors),
                                 first_failure=errors[:1])
        changes = sum(r["predicted"] != r["observed"] for r in record["records"])
        results.append(dict(id=i, observations=len(old), corrected=changes, scores=scores))
    return dict(fingerprint=seed, modules=results)


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])), indent=2))
