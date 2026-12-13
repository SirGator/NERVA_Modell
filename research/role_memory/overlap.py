"""Descriptive decomposition of paired full-answer differences after the decoder check."""

import argparse
from collections import Counter
from pathlib import Path
from allocation.corpus import strict
from capability_lab.experiment import signature, read, check
from corroboration.evaluate import write
from .corpus import block


def decompose(rows, truth, a, b):
    groups = {k: Counter() for k in ("both", "only_nerva", "only_reference", "neither")}
    for q, (i, x), (j, y) in zip(rows, a, b, strict=True):
        target, spans = truth[q.key]
        left = i == target
        right = j == target
        k = (
            ("both" if right else "only_nerva")
            if left
            else ("only_reference" if right else "neither")
        )
        u = list(map(tuple, x)) == spans
        v = list(map(tuple, y)) == spans
        win = left and u
        other = right and v
        groups[k].update(
            dict(
                n=1,
                full_nerva=int(win),
                full_reference=int(other),
                gain=int(win and not other),
                loss=int(other and not win),
                all_roles_nerva=int(u),
                all_roles_reference=int(v),
            )
        )
    return groups


def run(data, mixed, decoded, out):
    lines, _, truth = block(data, "test", True)
    texts = signature([(q.key, q.text) for q in lines])
    ids = {q.key for q in strict(data)}
    n = read(mixed / "transfer.json.gz")
    r = read(decoded / "reference.json.gz")
    check(n["inputs"] == r["inputs"] == texts, "different inputs")
    pairs = list(zip(lines, n["answers"]["mixed"], r["answers"], strict=True))
    report = {}
    for part in ("all", "strict"):
        rows = [row for row in pairs if part == "all" or row[0].key in ids]
        subset, a, b = zip(*rows, strict=True)
        report[part] = decompose(subset, truth, a, b)
        print(part, report[part])
    write(out / "overlap.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "mixed", "decoded", "out"):
        p.add_argument(key, type=Path)
    run(**vars(p.parse_args()))
