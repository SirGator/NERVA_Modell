"""Blind before/after comparison against exhaustive ordered pairs."""
from itertools import product
import json
from pathlib import Path
import sys
import subprocess

from .check_patch import recover
from .verify import examples


def evaluate(root):
    level = root / "level"
    fingerprint, _ = recover(level, "gauge.py", root / "frozen")
    settings = examples(fingerprint)
    settings["exhaustive"] = [list(xs) for n in range(1, 8)
                              for xs in product((-8, 4, 9), repeat=n)]
    settings["public"] = [x for x, _ in json.loads((level / "fixture/cases.json").read_text())]
    scores = {"fingerprint": fingerprint}
    for key, path in (("before", level / "fixture"), ("after", level / "repaired/project")):
        scores[key] = {}
        for label, inputs in settings.items():
            proc = subprocess.run([sys.executable, "-I", "-B", "-S", path / "gauge.py"],
                                  input="".join(json.dumps(xs) + "\n" for xs in inputs), text=True,
                                  check=True, timeout=30, capture_output=True)
            correct = 0
            for xs, line in zip(inputs, proc.stdout.splitlines(), strict=True):
                loss = max((x - y for i, x in enumerate(xs) for y in xs[i:]), default=None)
                correct += int(json.loads(line) == {"readings": len(xs), "loss": loss})
            scores[key][label] = dict(correct=correct, total=len(inputs))
    return scores


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])), indent=2))
