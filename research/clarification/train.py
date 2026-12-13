"""Learn the two counters, set first-view thresholds on development, freeze policy."""

import argparse
from pathlib import Path
from collections import Counter
import numpy as np
from allocation.corpus import partition
from capability_lab.choice import call
from capability_lab.experiment import read, check, signature, save
from corroboration.evaluate import write
from .crossfit import probe
from .sources import view
from .policy import (
    POLICIES,
    fit_mix,
    mix,
    receptors,
    indices,
    choose,
    scores,
    threshold,
    assignments,
)


def check_state(n, examples, state):
    x = np.zeros((n, 4), dtype=np.int64)
    for cue, a, b, t in examples:
        x[cue] += np.array([1, a != t, a != t and b == t, a == t and b != t])
    return all(
        list(row) == [r["total"], r["error"], r["repair"], r["harm"]]
        for row, r in zip(x, state, strict=True)
    )


def teach(binary, cross):
    rows = []
    for i in range(8):
        f = read(cross / f"fold-{i}.json.gz")
        check(f["id"] == i, "wrong fold index")
        rows.extend(
            zip(f["keys"], f["first"], f["second"], f["attributes"], f["targets"], strict=True)
        )
    keys, a, b, attrs, y = zip(*rows, strict=True)
    check(len(set(keys)) == len(keys), "duplicate teaching")
    weight, history = fit_mix(a, b, y)
    active = [receptors(v, attr) for v, attr in zip(a, attrs, strict=True)]
    names = sorted({x for row in active for x in row})
    stimuli = indices(active, names)
    lessons = [
        [cue, choose(x), choose(mix(x, z, weight)), t]
        for x, z, t, cue in zip(a, b, y, stimuli, strict=True)
    ]
    changes = Counter(
        ("gain" if p != t and q == t else "loss" if p == t and q != t else "tie")
        for _, p, q, t in lessons
    )
    request = dict(op="clarify", inputs=len(names), lessons=lessons)
    (r,) = call(binary, "allocate", [request])
    check(check_state(len(names), lessons, r["state"]), "event mismatch")
    (rev,) = call(binary, "allocate", [dict(request, lessons=lessons[::-1])])
    check(rev["state"] == r["state"], "ordering changed final counts")
    return dict(names=names, state=r["state"], weight=weight, course=signature(request)), dict(
        mixture=history, changes=dict(changes), examples=len(keys), channels=len(names)
    )


def run(binary, data, source, base, cross, out):
    model = read(base / "best.json.gz")
    gate, training = teach(binary, cross)
    a = view(source, "validation", "first")
    v = probe(binary, model, a)
    rows = scores(binary, gate, a, v, set(model["vocabulary"]))
    limits = {m: threshold(rows, m) for m in POLICIES}
    actions = assignments(rows, limits)
    check(
        all(actions[m + "-online"] == actions[m + "-20"] for m in POLICIES),
        "invalid dev thresholds",
    )
    b = view(source, "validation", "second")
    check([q.key for q in a] == [q.key for q in b], "wrong dev pairs")
    w = probe(binary, model, b)
    _, names, truth = partition(data, "validation", True)
    check(names == model["names"], "wrong classes")
    effects = [
        int(choose(mix(x, z, gate["weight"])) == truth[q.key]) - int(choose(x) == truth[q.key])
        for x, z, q in zip(v, w, a, strict=True)
    ]
    gains = {m: sum(effects[i] for i in actions[m + "-20"]) for m in POLICIES}
    chosen = max(POLICIES, key=lambda m: gains[m])
    gate.update(
        limits=limits,
        chosen=chosen,
        base=signature([model["training"], model["names"], model["state"]]),
    )
    save(out / "gate.json.gz", gate)
    write(
        out / "selection.json",
        dict(
            training=training,
            questions=len(actions["value-20"]),
            n=len(rows),
            gains=gains,
            chosen=chosen,
            limits=limits,
            weight=gate["weight"],
            frozen=signature(gate),
        ),
    )
    print(training)
    print(chosen, gains, len(rows), gate["weight"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "source", "base", "cross", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
