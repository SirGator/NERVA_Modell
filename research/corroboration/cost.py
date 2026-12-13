"""Amortized annotation costs and exact random-order expectation."""

import argparse
from hashlib import sha256
from pathlib import Path
from math import comb, ceil
from capability_lab.experiment import check
from .pairs import pairs, groups, fold, votes, gold
from .synapses import learn
from .panel import orientation, dialogue
from .transfer import birds, lesson
from .evaluate import write


def uniform(n, k, target):
    # Probability of matching the actual target, in uniformly permuted sets.
    j = k if target else n - k
    return (comb(j, 3) + comb(j, 2) * (n - j)) / comb(n, 3), 2 + 2 * k * (n - k) / (n * (n - 1))


def cost(binary, data, groups, labels, n):
    table = {}
    width = len(next(iter(data.values())))
    check(all(len(x) == width for x in data.values()), "panel width")
    for size in (0, 4, 16, 64, 256, None):
        split = []
        for f in range(5):
            allowed = sorted(
                (k for k in data if fold(groups[k]) != f),
                key=lambda k: sha256(("12680:" + k).encode()).hexdigest(),
            )
            if size is not None and size > len(allowed):
                break
            train = allowed[:size]
            test = sorted(set(data) - set(allowed))
            observations = {k: dict(data[k]) for k in test}
            avail = {k: list(obs) for k, obs in observations.items()}
            rows = list(lesson(data[k] for k in train))
            if rows:
                (state,) = learn(binary, [(n, rows)])
                w = state["weights"]
            else:
                w = [[0.5, 0.5]] * (2 * n)
            replies = dialogue(binary, test, avail, w, lambda k, j: observations[k][j])
            expected = costs = 0.0
            for k, report in observations.items():
                a, c = uniform(
                    width, sum(orientation(w, j, bit) for j, bit in report.items()), labels[k]
                )
                expected += a
                costs += c
            split.append(
                dict(
                    train=len(train) * width,
                    test=len(test),
                    asked=sum(r["requests"] for r in replies.values()),
                    correct=sum(r["bit"] == labels[k] for k, r in replies.items()),
                    uniform_hits=expected,
                    uniform_cost=costs,
                )
            )
        if len(split) != 5:
            continue

        def total(k):
            return sum(r[k] for r in split)

        spent = total("asked")
        upfront = total("train") / 5
        count = total("test")
        check(count == len(data), "test size")
        table[str(size) if size is not None else "all"] = dict(
            folds=split,
            upfront=upfront,
            questions=count,
            spent=spent,
            hits=total("correct"),
            uniform=total("uniform_hits") / count,
            expected=total("uniform_cost") / count,
            break_even=ceil(upfront / (width - spent / count)),
        )
    return table


def run(binary, root, blue, out):
    d, y = birds(blue)
    report = dict(
        text=cost(binary, votes(root), groups(pairs(root)), gold(root), 164),
        birds=cost(binary, d, {k: k for k in d}, y, 39),
    )
    write(out / "costs.json", report)
    for k, t in report.items():
        print(k, [(i, v["hits"], v["spent"], v["break_even"]) for i, v in t.items()])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "blue", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
