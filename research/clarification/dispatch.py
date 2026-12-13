"""Separate early request, later description and intervention controls."""

import argparse
from pathlib import Path
from allocation.corpus import draw
from capability_lab.experiment import read, save, check, signature
from corroboration.evaluate import read as load
from .crossfit import probe
from .sources import view
from .policy import scores, choose, assignments, mix


def seal(out, a, values, rows, limits, weight, config):
    check(
        all(
            q.key == r["key"] and r["choice"] == choose(v) and draw(q.group, 13001) == r["tie"]
            for q, v, r in zip(a, values, rows, strict=True)
        ),
        "mismatched assignment",
    )
    actions = assignments(rows, limits)
    check(len({q.group for q in a}) == len(rows), "overlapping views")
    doc = dict(
        inputs=signature([(q.key, q.text) for q in a]),
        rows=rows,
        actions=actions,
        values=values,
        weight=weight,
        limits=limits,
        config=config,
    )
    save(out / "first.json.gz", doc)
    print(
        "first",
        len(a),
        {m: len(s) for m, s in actions.items() if m.endswith("-online")},
        signature(doc),
    )


def arrange(a):
    indices = sorted(range(len(a)), key=lambda i: draw(a[i].group, 13003))
    perm = [None] * len(a)
    for i, j in zip(indices, indices[1:] + indices[:1], strict=True):
        check(i != j, "shuffle failed")
        perm[i] = j
    return perm


def finish(out, first, a, b, later):
    check(
        first["inputs"] == signature([(q.key, q.text) for q in a])
        and [r["key"] for r in first["rows"]] == [q.key for q in b],
        "changed inputs",
    )
    check(first["actions"] == assignments(first["rows"], first["limits"]), "actions changed")
    early = first["values"]

    def combine(values):
        return [choose(mix(x, y, first["weight"])) for x, y in zip(early, values, strict=True)]

    copy = combine(early)
    check(copy == [r["choice"] for r in first["rows"]], "copy changed decision")
    result = dict(
        choices=combine(later),
        copy=copy,
        swapped=combine([later[i] for i in arrange(a)]),
        second=[choose(z) for z in later],
        first=signature(first),
        inputs=signature([(q.key, q.text) for q in b]),
        values=later,
    )
    save(out / "later.json.gz", result)
    print("later", len(b), signature(result))


def run(binary, source, base, training, out, first):
    model = read(base / "best.json.gz")
    gate = read(training / "gate.json.gz")
    check(
        model["mode"] == "D"
        and gate["base"] == signature([model["training"], model["names"], model["state"]])
        and signature(gate) == load(training / "selection.json")["frozen"],
        "changed base",
    )
    a = view(source, "test", "first")
    if first is None:
        values = probe(binary, model, a)
        rows = scores(binary, gate, a, values, set(model["vocabulary"]))
        check(
            rows[::-1] == scores(binary, gate, a[::-1], values[::-1], set(model["vocabulary"])),
            "order effect",
        )
        seal(out, a, values, rows, gate["limits"], gate["weight"], signature(gate))
        return
    record = read(first / "first.json.gz")
    check(record["config"] == signature(gate), "configuration")
    b = view(source, "test", "second")
    # Replay only the requests of the development-selected online policy first.
    selected = record["actions"][gate["chosen"] + "-online"]
    actual = probe(binary, model, [b[i] for i in selected]) if selected else []
    # The all-requests arm is needed for the counterfactual analysis.
    values = probe(binary, model, b)
    check(actual == [values[i] for i in selected], "selected-only inputs differ")
    finish(out, record, a, b, values)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "source", "base", "training", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--first", type=Path)
    run(**vars(p.parse_args()))
