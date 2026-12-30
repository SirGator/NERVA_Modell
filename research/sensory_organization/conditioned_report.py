"""Confirm four decisions per fixed letter and position against matched contradictory practice."""

from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from statistics import mean

from .conditioned import CIRCUITS, SEEDS, designs, differential
from .estimates import estimate
from .scores import choice
from .selection import BITS, NOVEL, REVISION, TRAIN, VIEWS, check_family, metrics, parts
from .trials import read, targets, verify, write


def conditional(answers, seed, views):
    desired = targets(seed, 0)
    ok = {}
    for v, i, s, q in parts(views):
        ok[v, i, s, q] = all(
            choice(answers[w][v, i, s, q]) == (desired[i] if q ^ w == s else -2) for w in BITS
        )
    return {
        "query": mean(
            all(ok[v, i, s, q] for q in BITS) for v, i, s in product(views, range(4), BITS)
        ),
        "slot": mean(
            all(ok[v, i, s, q] for s in BITS) for v, i, q in product(views, range(4), BITS)
        ),
        "full": mean(
            all(ok[v, i, s, q] for s, q in product(BITS, BITS)) for v, i in product(views, range(4))
        ),
    }


def analyze(data):
    verify(data, SEEDS, designs(), revision=REVISION, checker=check_family)
    starts = {}
    for row in data:
        d = row["description"]
        spec, seed = d["spec"], d["seed"]
        batch = check_family(seed, spec, row["records"])
        scores = metrics(row)
        single = [dict(zip(parts(VIEWS), a[144:-1], strict=True)) for a in batch]
        values = {}
        for tag, views in (("seen", TRAIN), ("new", NOVEL)):
            f = scores["partial-" + tag]
            x = conditional(single, seed, views)
            if x["full"] != f["complete"]:
                raise ValueError("inconsistent octets")
            values.update({tag + "-" + k: v for k, v in (f | x).items() if k != "complete"})
            step = scores["first_cue-held-" + tag]
            values[tag + "-held"] = step["reassigned"]
            values[tag + "-held-items"] = step["items"]
        starts.setdefault(str(seed), {})[d["name"]] = values
    means = {
        k: {f: mean(x[k][f] for x in starts.values()) for f in val}
        for k, val in starts[str(SEEDS[0])].items()
    }
    comparisons = {
        c: {
            k: estimate(
                differential(starts, c, k),
                0.975 if k == "new-query" and c in CIRCUITS[:2] else 0.95,
            )
            for k in next(iter(means.values()))
        }
        for c in CIRCUITS
    }
    return {
        "starts": starts,
        "means": means,
        "comparisons": comparisons,
        "primary": {c: comparisons[c]["new-query"] for c in CIRCUITS[:2]},
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    result = analyze(read(args.archive))
    write(args.estimates, result)
    print(result["primary"])
