"""Choose on development only. No test references are needed to select the readout."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import write, read as load
from role_feedback.assessment import paired
from .course import MODES, WIDTHS, codes
from .pairs import inputs, labels, pairs
from .network import predicted


def f1(x, y):
    a, b = x
    c, d = y
    return 2 * max(0, min(b, d) - max(a, c)) / (b - a + d - c)


def metrics(pred, truth, ids):
    return dict(
        n=len(ids),
        hit=sum(pred[i] == truth[i] for i in ids),
        token_f1=sum(f1(pred[i], truth[i]) for i in ids) / max(1, len(ids)),
    )


def plans(x, groups, part, model, mode):
    record = read(model / (part + "_answers.json.gz"))
    net = load(model / "answer.json")
    check(
        record["digest"] == signature(x)
        and record["mode"] == mode
        and net["width"] == WIDTHS[mode]
        and record["net"] == net["digest"]
        and record["codes"] == signature(codes(groups, part, x, mode)),
        "model mismatch",
    )
    return {k: [q["span"] for q in record[k]] for k in ("auto", "given")}


def choose(stats):
    return min(MODES, key=lambda k: (-stats[k]["auto"]["hit"], WIDTHS[k], MODES.index(k)))


def select(data, groups, out, models):
    part = "dev"
    x = inputs(data, part)
    y = labels(data, part, "targets")
    stats = {}
    nets = {}
    for mode, model in zip(MODES, models, strict=True):
        responses = plans(x, groups, part, model, mode)
        stats[mode] = {k: metrics(p, y, range(len(x))) for k, p in responses.items()}
        nets[mode] = load(model / "answer.json")["digest"]
        print(mode, stats[mode], flush=True)
    choice = choose(stats)
    write(
        out / "policy.json",
        dict(stats=stats, choice=choice, nets=nets, groups=load(groups / "gates.json")["digest"]),
    )
    print("choice", choice, flush=True)


def bound(x, positions, y):
    blocks = defaultdict(Counter)
    for q, p, t in zip(x, positions, y, strict=True):
        blocks[tuple(q["tokens"]), p][tuple(t)] += 1
    return sum(max(c.values()) for c in blocks.values())


def joint(pred, y, duos, codes, locations):
    both = wrong = collapsed = identical = impossible = 0
    for i, j in duos:
        same = codes[i] == codes[j] and locations[i] == locations[j]
        if same:
            check(pred[i] == pred[j], "dependent on question outside its gate")
        ok = pred[i] == y[i] and pred[j] == y[j]
        both += ok
        wrong += pred[i] == y[j] and pred[j] == y[i]
        impossible += same and ok
        collapsed += same
        identical += pred[i] == pred[j]
    check(not impossible, "two disjoint targets at a fixed readout")
    return dict(n=len(duos), both=both, switched=wrong, collapsed=collapsed, identical=identical)


def compare(a, b, x):
    return paired(
        np.array(a, dtype=np.int64)[:, None],
        np.array(b, dtype=np.int64)[:, None],
        [z["group"] for z in x],
    )


def inspect(data, groups, loc, policy, out, models):
    selected = load(policy / "policy.json")
    choice = selected["choice"]
    check(
        choice == choose(selected["stats"])
        and selected["groups"] == load(groups / "gates.json")["digest"],
        "invalid development choice",
    )
    results = {}
    for part in ("test", "gs"):
        x = inputs(data, part)
        y = labels(data, part, "targets")
        pos = labels(data, part, "locations")
        auto = predicted(loc, part, x)
        doc = read(groups / (part + "_codes.json.gz"))
        known = doc["known"]
        duos = list(pairs(x, pos, y))
        sets = dict(
            known=[i for i, v in enumerate(known) if v],
            novel=[i for i, v in enumerate(known) if not v],
            correct_position=[i for i, p in enumerate(pos) if p == auto[i]],
            wrong_position=[i for i, p in enumerate(pos) if p != auto[i]],
        )
        stats = {}
        hits = {}
        cap = bound(x, pos, y)
        for mode, model in zip(MODES, models, strict=True):
            check(
                load(model / "answer.json")["digest"] == selected["nets"][mode], "changed readout"
            )
            responses = plans(x, groups, part, model, mode)
            c = codes(groups, part, x, mode)
            stats[mode] = {}
            for version, values in responses.items():
                p = pos if version == "given" else auto
                main = metrics(values, y, range(len(x)))
                if version == "given" and mode in ("blind", "wide"):
                    check(main["hit"] <= cap, "class bound")
                main.update(pair=joint(values, y, duos, c, p))
                main.update({k: metrics(values, y, ids) for k, ids in sets.items()})
                stats[mode][version] = main
                hits[mode + "_" + version] = [a == b for a, b in zip(values, y, strict=True)]
            print(
                part,
                mode,
                stats[mode]["auto"]["hit"],
                stats[mode]["given"]["hit"],
                stats[mode]["auto"]["pair"],
                flush=True,
            )
        reference = hits[choice + "_auto"]
        result = dict(
            n=len(y),
            anchor=len(sets["correct_position"]),
            bound=cap,
            stats=stats,
            contrasts={
                k: compare(reference, v, x)
                for k, v in hits.items()
                if k.endswith("_auto") or k == choice + "_given"
            },
        )
        results[part] = result
    write(out / "metrics.json", dict(choice=choice, results=results))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in ((select, "data groups out"), (inspect, "data groups loc policy out")):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=Path)
        cmd.add_argument("models", type=Path, nargs=len(MODES))
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
