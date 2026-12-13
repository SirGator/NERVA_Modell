"""Cross-check both single-fragment and ordered-copy bounds in Lean."""

import argparse
from pathlib import Path
import subprocess
from capability_lab.experiment import check, read
from corroboration.evaluate import read as load
from role_feedback.corpus import fingerprint
from .trees import annotated, freeze, leaves
from .limits import burden


def record(terms, goal, before, after):
    ids = {}

    def codes(words):
        return ",".join(str(ids.setdefault(t, len(ids))) for t in words)

    n = burden(terms, goal)
    bits = (0 <= n <= 1, n >= 0, before == goal, after == goal)
    return "|".join([*(str(int(b)) for b in bits), codes(terms), *(codes(t) for t in leaves(goal))])


def verify(math, data, sealed, report, out):
    lines, _, truth = annotated(data, "test")
    doc = read(sealed / "bound.json.gz")
    check(doc["inputs"] == fingerprint(lines), "input drift")
    rows = [
        record(q.terms, truth[q.key], freeze(x), freeze(y))
        for q, x, y in zip(lines, doc["answers"]["separate"], doc["answers"]["chosen"], strict=True)
    ]
    results = load(report / "limits.json")
    expected = [
        len(rows),
        results["contiguous"]["n"],
        results["ordered_limit"],
        results["all"]["results"]["separate"]["exact"],
        results["all"]["results"]["chosen"]["exact"],
    ]

    def run(name, data):
        path = out / name
        with path.open("x") as f:
            f.write("\n".join(data) + "\n")
        return subprocess.run(
            [
                "lake",
                "env",
                "lean",
                "-DwarningAsError=true",
                "--run",
                "research/validation/ReplaySegmentMemory.lean",
                str(path.resolve()),
            ],
            cwd=math,
            capture_output=True,
            text=True,
        )

    actual = run("copy.txt", rows)
    check(
        actual.returncode == 0 and actual.stdout.strip() == ",".join(map(str, expected)),
        actual.stdout + actual.stderr,
    )
    bad = run("wrong.txt", [("0" if rows[0][0] == "1" else "1") + rows[0][1:]])
    check(
        bad.returncode != 0 and "inconsistent copy flags" in bad.stdout + bad.stderr,
        "missed invalid flag",
    )
    impossible = run("impossible.txt", ["0|0|0|1|1,2,3|3,1"])
    check(
        impossible.returncode != 0
        and "impossible reported hit" in impossible.stdout + impossible.stderr,
        "missed impossible output",
    )
    print("verified", expected, "both negative controls rejected")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("math", "data", "sealed", "report", "out"):
        p.add_argument(name, type=Path)
    verify(**vars(p.parse_args()))
