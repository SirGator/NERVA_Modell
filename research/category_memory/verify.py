"""Independently replay every assignment, from initial centers to unchanged winners."""

import argparse
from pathlib import Path
import subprocess
from capability_lab.experiment import check, read
from corroboration.evaluate import write
from .learn import SIZES


def run(math, profiles, out):
    def invoke(path):
        return subprocess.run(
            [
                "lake",
                "env",
                "lean",
                "-DwarningAsError=true",
                "--run",
                "research/validation/ReplayCategoryMemory.lean",
                str(path.resolve()),
            ],
            cwd=math,
            capture_output=True,
            text=True,
        )

    for name, row, error in [
        ("winner", "1 0", "unexpected assignment"),
        ("index", "0 2", "invalid labels"),
    ]:
        path = out / (name + ".txt")
        path.write_text(f"2 2 2 1\n10 0\n10 1\n0 1\n{row}\n")
        result = invoke(path)
        check(
            result.returncode != 0 and error in result.stderr + result.stdout,
            "negative control " + name,
        )
    print("both controls rejected", flush=True)
    records = []
    for size in SIZES:
        trace = read(profiles / f"trace{size}.json.gz")
        labels = trace["labels"]
        changes = sum(
            sum(i != j for i, j in zip(a, b, strict=True))
            for a, b in zip(labels[:-1], labels[1:], strict=True)
        )
        expected = [len(labels[0]), size, len(labels) - 1, changes]
        result = invoke(profiles / f"profile{size}.txt")
        check(
            result.returncode == 0 and result.stdout.strip() == ",".join(map(str, expected)),
            result.stdout + result.stderr,
        )
        print("verified", expected, flush=True)
        records.append(expected)
    write(out / "replay.json", dict(verified=records))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("math", "profiles", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
