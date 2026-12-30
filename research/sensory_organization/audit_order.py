"""Independently identify complete reversal groups directly in the motor recordings."""

import random
from argparse import ArgumentParser
from itertools import product

import numpy as np

from .audit_confirmation import fires
from .trials import read


def recount(trials, estimates):
    starts = range(29300, 29340)
    designs = ("per_cell-split", "per_cell-reverse", "per_contact-split", "per_contact-reverse")
    controls = ("frozen", "identity", "sorted")
    expected = set(product(starts, (*designs, *controls)))
    checks = 0
    values = {}
    for trial in trials:
        cfg = trial["description"]
        seed, name = cfg["seed"], cfg["name"]
        expected.remove((seed, name))
        ports = list(range(4))
        random.Random(f"ports/{seed}").shuffle(ports)
        cases = (
            ("ordered", "sorted")
            if name in controls
            else ("ordered", "sorted", "first", "last", "flat", "faster", "slower")
        )
        stages = [r["response"]["series"] for r in trial["records"]]
        if len(stages) != 2 or stages[0][0] != stages[1][0]:
            raise ValueError("unmatched assignments")
        answers = []
        for baseline, after in stages:
            probes = after["responses"]
            if (
                len(probes) != 48 * len(cases) + 1
                or fires(probes[-1]) is not None
                or after["step"] != 72
            ):
                raise ValueError("wrong probe panel")
            answers.append([fires(response) for response in probes[:-1]])
        for i, condition in enumerate(cases):
            for j, group in enumerate(("seen", "new")):
                pairs = adjacent = whole = 0
                for view in range(3):
                    start = i * 48 + j * 24 + view * 8
                    correct = set()
                    for k in range(8):
                        edge, d = divmod(k, 2)
                        goal = (edge + d) % 2 if name == "identity" else d
                        if [r[start + k] for r in answers] == [ports[goal], ports[1 - goal]]:
                            correct.add(k)
                    passed = {z for z in range(4) if {2 * z, 2 * z + 1} <= correct}
                    pairs += len(passed)
                    adjacent += len(passed & {(k + 1) % 4 for k in passed})
                    whole += int(len(passed) == 4)
                if (
                    condition in ("sorted", "flat", "first", "last")
                    and name != "identity"
                    and adjacent
                ):
                    raise ValueError("single-frame shortcut")
                ref = estimates["starts"][str(seed)][name][f"{condition}_{group}"]
                for key, score in (
                    ("both", pairs / 12),
                    ("adjacent", adjacent / 12),
                    ("whole", whole / 3),
                ):
                    if abs(ref[key] - score) > 1e-12:
                        raise ValueError("discrepant case count")
                    checks += 1
                if condition == "ordered":
                    values[seed, name, group] = adjacent
    if expected:
        raise ValueError("incomplete order experiment")
    draws = np.random.default_rng(20261230).integers(0, 40, size=(99999, 40))
    result = {"checks": checks}
    for group in ("seen", "new"):
        x, y = [
            np.array(
                [
                    sum(values[s, mode + "-" + t, group] for t in ("split", "reverse"))
                    for s in starts
                ]
            )
            for mode in ("per_cell", "per_contact")
        ]
        diff = y - x
        ref = estimates["primary"][group]
        ci = np.quantile(diff[draws].sum(axis=1), [0.0125, 0.9875]) / 960
        if abs(sum(diff) / 960 - ref["mean"]) > 1e-12 or not np.allclose(
            ci, ref["interval"], rtol=0, atol=1e-10
        ):
            raise ValueError("different reversal interval")
        result[group] = [int(x.sum()), int(y.sum()), 960]
    return result


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive")
    p.add_argument("estimates")
    args = p.parse_args()
    print(recount(read(args.archive), read(args.estimates)))
