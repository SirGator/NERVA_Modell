"""Search for stationary relay settings that pass complete pairs and missing images together."""

from itertools import product
from statistics import mean

from sensory_organization.competition import gated
from sensory_organization.temporal import (
    PAIRS,
    assess,
    build,
    capture,
    check_family,
    choose,
    mask,
    readout,
    run,
)
from sensory_organization.trials import targets

from .validation import REVISION

SEEDS = list(range(30570, 30576))


def original(**options):
    return gated(**({"threshold": 1.08, "span": 0.08, "inhibition": 0.75} | options))


def designs():
    grid = {
        f"image{int(x)}_inhibition{int(y)}": original(image=x / 100, inhibition=y / 100)
        for x, y in product((30, 45, 60, 75, 90), (0, 15, 30, 45, 60))
    }
    threshold = {
        f"threshold{t}": original(threshold=t / 100) for t in (104, 106, 110, 112, 114, 116, 118)
    }
    return {"original": original(), **grid, **threshold}


def outcomes(n, answers, inputs, config=None):
    # Each unfamiliar view has six pairs and four single signs. A joint
    # pass requires both orders, both questions, both meanings, plus all
    # presentations with one image missing, for the two signs in that pair.
    ports = targets(n, 0)
    config = config or {}
    full = []
    pure = []
    hits = []
    quiet = []
    present = []
    silent = []
    complete = []
    for i in range(3):
        singles = []
        faithful = []
        for j in range(4):
            one = []
            exact = []
            for pos, q in product(range(2), repeat=2):
                k = 192 + 16 * i + 4 * j + 2 * pos + q
                w = pos ^ q
                a, b = answers[w][k], answers[1 - w][k]
                hits.append(choose(a) == ports[j])
                quiet.append(choose(b) == -2)
                present.append(readout(a, config) == mask(inputs[k]["frames"][0]["cue"]))
                silent.append(readout(b, config) == 0)
                one.append(hits[-1] and quiet[-1])
                exact.append(present[-1] and silent[-1])
            singles.append(all(one))
            faithful.append(all(exact))
            complete.append(all(one))
        for p, (left, right) in enumerate(PAIRS):
            movements = [singles[left], singles[right]]
            internal = [faithful[left], faithful[right]]
            for rev, q, w in product(range(2), repeat=3):
                k = 72 + 24 * i + 4 * p + 2 * rev + q
                slot = q ^ w
                cells = answers[w][k]
                idx = (left, right)[rev ^ slot]
                movements.append(choose(cells) == ports[idx])
                internal.append(readout(cells, config) == mask(inputs[k]["frames"][slot]["cue"]))
            full.append(all(movements))
            pure.append(all(internal))
    return {
        "present": hits,
        "quiet": quiet,
        "routed": present,
        "empty": silent,
        "single": complete,
        "full": full,
        "exact": pure,
    }


def joint(n, answers, inputs):
    return {k: mean(s) for k, s in outcomes(n, answers, inputs).items()}


def describe(rows):
    results = {}
    for row in rows:
        meta = row["description"]
        n, s = meta["seed"], meta["spec"]
        cases = check_family(n, s, row["records"])
        probes = build(n, 0, s)["probes"]
        summary = assess(n, cases, probes)
        summary["joint"] = joint(n, cases, probes)
        results.setdefault(str(n), {})[meta["name"]] = summary
    means = {
        k: {
            v: {m: mean(s[k][v][m] for s in results.values()) for m in fields}
            for v, fields in tests.items()
        }
        for k, tests in next(iter(results.values())).items()
    }
    return {"starts": results, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
