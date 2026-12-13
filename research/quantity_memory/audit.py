"""Export binary branch hits and bounded numerical interventions to Lean."""

from collections import defaultdict
import argparse
import json
from pathlib import Path
from capability_lab.experiment import read, check
from .corpus import EXAMS


def export(judge, pairs, out):
    for part in EXAMS:
        groups = defaultdict(list)
        for row in read(judge / (part + "_graded.json.gz"))["rows"]:
            groups[row["group"]].append(
                [row["marks"][k][0] for k in ("text", "numeric", "latent")] + [int(row["op"] >= 2)]
            )
        with (out / (part + ".txt")).open("x") as f:
            for i, g in enumerate(groups.values()):
                print(i, *(z for records in g for z in records), file=f)
    rows = json.loads((pairs / "traces.json").read_bytes())
    with (out / "quantity.txt").open("x") as f:
        for i, r in enumerate(rows):
            check(r["index"] == 8 * (i // 4) + i % 4, "changed pair order")
            emit = [
                i,
                len(r["values"]),
                *r["values"],
                *r["coef"],
                r["target"],
                r["changed"],
                int(r["stable"]),
            ]
            if r["stable"]:
                emit.extend([*r["e"], int(r["before"]), int(r["after"])])
            print(*emit, file=f)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("judge", "pairs", "out"):
        p.add_argument(name, type=Path)
    export(**vars(p.parse_args()))
