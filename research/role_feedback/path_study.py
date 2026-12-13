"""An explicitly exploratory comparison with unchanged and recomputed intent choices."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from clarification.crossfit import probe
from corroboration.evaluate import read as load, write
from role_memory.integration import combine, priority
from role_memory.signals import currents, extract
from .circuit import model, request, respond, gaps, route
from .corpus import sample, fingerprint, subsets
from .fit import describe, summary
from .selection import compute, matches
from .assessment import summarize, simple, paired

BASE = {"mix": 0.25, "offset": -0.125}


def branch(folder, info):
    meta = load(folder / "training.json")
    net = read(folder / "trajectory.json.gz")
    check(summary(net) == meta["model"] and meta["base"] == signature(info), "path model changed")
    check(
        net["mode"] == "sequence"
        and net["names"] == info["roles"]
        and net["intents"] == info["intents"],
        "wrong labels",
    )
    return net


def candidates(binary, models, trajectory, info, lines, initial, kind):
    both = lines + lines
    ids = [row[0] for row in initial["first"] + initial["second"]]
    direct, _ = currents(binary, model(models, info, "joint"), both, ids)
    net = model(models, info, "sequence") if kind == "old" else branch(trajectory, info)
    seq, m = currents(binary, net, both, ids)

    def read_at(config):
        scores, edges = combine(direct, seq, m, config["mix"], config["offset"])
        answers = extract(both, ids, info["roles"], scores, edges)
        return answers[: len(lines)], answers[len(lines) :]

    return read_at


def again(binary, models, info, lines, initial, policy, first, second):
    view = policy["deployed"]
    if view == "silent":
        return [False] * len(lines)
    config = policy["selected"][view]
    if view == "neutral":
        bundle = initial
    else:
        key = "typed" if view == "stable" else view
        net = model(models, info, key)
        choices = [(a[0], b[0]) for a, b in zip(first, second, strict=True)]

        def votes(rows):
            items = describe(lines, [r[1] for r in rows], info["roles"], key)
            return gaps(probe(binary, net, items), choices)

        values = votes(first)
        if view == "stable":
            values = [min(a, b) for a, b in zip(values, votes(second), strict=True)]
        bundle = dict(gap=initial["gap"], signals={view: values})
    (bits,) = respond(binary, [request(bundle, view, config["gain"], config["hold"])])
    return bits


def merge(first, second, bits):
    return route(dict(first=first, second=second), bits)


def run(binary, data, models, trajectory, development, initial, out, tuning=None):
    info = load(models / "readers.json")
    policy = load(development / "policy.json")
    dev = tuning is None
    lines, truth, _ = sample(data, "eval" if dev else "test", dev)
    original = read(initial / "voltages.json.gz")
    check(
        fingerprint(lines) == original["inputs"] and original["models"] == signature(info),
        "input or model changed",
    )
    old = compute(binary, original, policy)
    if not dev:
        # JSON loads the tuples of threshold settings as arrays.
        check(signature(old) == signature(read(initial / "answers.json.gz")), "top offers changed")
    pinned = old["bits"][policy["deployed"]]
    spec = dict(policy=signature(policy), training=signature(load(trajectory / "training.json")))
    if not dev:
        selection = load(tuning / "choice.json")
        check(selection["inputs"] == spec, "changed training")

    def score(ans):
        return sum(matches(q, a, truth, info["intents"]) for q, a in zip(lines, ans, strict=True))

    answers = {"original": old["answers"]["deployed"]}
    details = {}
    choices = {}
    for kind in ("old", "new"):
        at = candidates(binary, models, trajectory, info, lines, original, kind)
        x, y = at(BASE)
        answers[kind + "_fixed"] = merge(x, y, pinned)
        if kind == "old":
            check(x == original["first"] and y == original["second"], "wrong baseline")
        if dev:
            grid = []
            for mix in (0.0, 0.25, 0.5, 0.75, 1.0):
                for offset in (-0.25, -0.125, 0.0, 0.125, 0.25):
                    row = dict(mix=mix, offset=offset)
                    guesses = merge(*at(row), pinned)
                    grid.append(dict(**row, complete=score(guesses)))
            details[kind] = grid
            setting = min(grid, key=priority)
        else:
            setting = selection["settings"][kind]
        choices[kind] = setting
        first, second = at(setting)
        answers[kind + "_pinned"] = merge(first, second, pinned)
        bits = again(binary, models, info, lines, original, policy, first, second)
        answers[kind + "_fresh"] = merge(first, second, bits)
        answers[kind + "_first"] = first
        answers[kind + "_second"] = second
        del at
        print(kind, setting, flush=True)
    check(answers["original"] == answers["old_fixed"], "changed original")
    if dev:
        counts = {k: score(a) for k, a in answers.items()}
        candidates_order = ["original", "old_fresh", "old_pinned", "new_fresh", "new_pinned"]
        chosen = max(candidates_order, key=counts.get)
        check(counts["original"] == policy["selected"][policy["deployed"]]["full"], "dev binding")
        print(counts, chosen, flush=True)
        write(
            out / "choice.json",
            dict(inputs=spec, chosen=chosen, counts=counts, settings=choices, grid=details),
        )
    else:
        check(truth is None, "test access")
        answers["chosen"] = answers[selection["chosen"]]
        save(
            out / "paths.json.gz",
            dict(inputs=fingerprint(lines), selection=signature(selection), answers=answers),
        )
        print("sealed", len(lines))


def assess(data, models, tuning, blind, reference, out):
    info = load(models / "readers.json")
    rows, truth, nested = sample(data, "test", True)
    sel = load(tuning / "choice.json")
    doc = read(blind / "paths.json.gz")
    ref = read(reference / "reference.json.gz")
    check(doc["inputs"] == fingerprint(rows) and doc["selection"] == signature(sel), "selection")
    if info["corpus"] == "massive":
        check(ref["inputs"] == signature([(q.key, q.text) for q in rows]), "wrong reference")
    else:
        check(ref["intents"] == info["intents"] and ref["inputs"] == doc["inputs"], "reference")
    answers = doc["answers"]
    answers["reference"] = ref["answers"]
    results = {k: summarize(rows, a, truth, info["intents"]) for k, a in answers.items()}
    report = dict(chosen=sel["chosen"])
    contrasts = [
        ("new_fixed", "old_fixed"),
        ("new_pinned", "old_pinned"),
        ("new_fresh", "old_fresh"),
        ("chosen", "original"),
        ("chosen", "reference"),
    ]
    for part, ids in subsets(data, rows, nested).items():
        local = {k: v[ids] for k, v in results.items()}
        scores = {k: simple(v) for k, v in local.items()}
        groups = [rows[i].group for i in ids]
        comparisons = {a + " vs " + b: paired(local[a], local[b], groups) for a, b in contrasts}
        limits = {
            k: int((local[k + "_first"][:, 0] | local[k + "_second"][:, 0]).sum())
            for k in ("old", "new")
        }
        report[part] = dict(results=scores, paired=comparisons, limits=limits)
        print(part, {k: v["full"] for k, v in scores.items()}, limits)
    write(out / "paths.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for name, fn, params in [
        ("predict", run, "binary data models trajectory development initial out"),
        ("assess", assess, "data models tuning blind reference out"),
    ]:
        cmd = sub.add_parser(name)
        cmd.set_defaults(fn=fn)
        for key in params.split():
            cmd.add_argument(key, type=Path)
        if name == "predict":
            cmd.add_argument("--tuning", type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
