"""Freeze outer readers and compare direction with an additional forward course."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, signature, read, save
from corroboration.evaluate import read as load, write
from role_feedback.ask import infer
from role_feedback.corpus import fingerprint, sample, subsets
from role_feedback.selection import matches
from role_feedback.assessment import simple, summarize, paired
from role_memory.signals import extract
from .decode import metadata, signals, combine_readers
from .fit import DIRECTIONS


def tag(direction, j):
    return direction + str(j) if j else "original"


def priority(row):
    return -row["hits"], row["quarter"], row["direction"]


def predict(binary, data, base, trained, out, settings=None):
    dev = settings is None
    lines, truth, _ = sample(data, "eval" if dev else "test", dev)
    files, info, config = metadata(base, trained)
    actual, _, names = infer(binary, base, lines, info["corpus"])
    if not dev:
        fixed = load(settings / "selection.json")
        check(
            truth is None and fixed["training"] == signature(files), "test exposure or model drift"
        )
        sealed = read(base / "predictions/paths.json.gz")
        check(
            sealed["inputs"] == fingerprint(lines) and sealed["answers"]["chosen"] == actual,
            "old decisions",
        )
    ids = [v[0] for v in actual]
    roles = info["roles"]
    original = signals(binary, base, trained, lines, ids, "original")
    check(extract(lines, ids, roles, *original) == actual, "baseline")
    rows = {"original": actual}
    for direction in DIRECTIONS:
        extra = signals(binary, base, trained, lines, ids, direction)
        for j in range(1, 5):
            rows[tag(direction, j)] = combine_readers(
                lines, ids, roles, original, extra, direction, j / 4
            )
        print(direction, len(actual), flush=True)
    if dev:
        grid = []
        for d in DIRECTIONS:
            for j in range(5):
                name = tag(d, j)
                successes = sum(
                    matches(q, a, truth, names) for q, a in zip(lines, rows[name], strict=True)
                )
                grid.append(dict(direction=d, quarter=j, hits=successes, name=name))
        chosen = min(grid, key=priority)
        check(
            rows["original"] and grid[0]["hits"] == config["counts"][config["chosen"]],
            "baseline dev",
        )
        write(out / "selection.json", dict(training=signature(files), grid=grid, chosen=chosen))
        print([(r["name"], r["hits"]) for r in grid], chosen)
    else:
        rows["chosen"] = rows[fixed["chosen"]["name"]]
        save(
            out / "answers.json.gz",
            dict(inputs=fingerprint(lines), selection=signature(fixed), names=names, rows=rows),
        )
        print("sealed", len(lines))


def assess(data, settings, blind, reference, out):
    choice = load(settings / "selection.json")
    doc = read(blind / "answers.json.gz")
    check(signature(choice) == doc["selection"], "different selection")
    lines, truth, nested = sample(data, "test", True)
    check(doc["inputs"] == fingerprint(lines), "changed inputs")
    rows = doc["rows"]
    comparisons = [
        ("reverse2", "forward2"),
        ("reverse2", "original"),
        ("forward2", "original"),
        ("chosen", "original"),
    ]
    if reference is not None:
        ref = read(reference / "reference.json.gz")
        check(
            ref["inputs"]
            == (doc["inputs"] if data.is_file() else signature([(q.key, q.text) for q in lines])),
            "reference",
        )
        if data.is_file():
            check(ref["intents"] == doc["names"], "reference alphabet")
        rows["reference"] = ref["answers"]
        comparisons.append(("chosen", "reference"))
    counts = {k: summarize(lines, a, truth, doc["names"]) for k, a in rows.items()}
    report = dict(chosen=choice["chosen"])
    for part, ids in subsets(data, lines, nested).items():
        local = {k: v[ids] for k, v in counts.items()}
        group = [lines[i].group for i in ids]
        contrasts = {a + " vs " + b: paired(local[a], local[b], group) for a, b in comparisons}
        new = {}
        for d in DIRECTIONS:
            initial = local["original"][:, 0]
            other = local[d + "4"][:, 0]
            joint = local[d + "2"][:, 0]
            new[d] = dict(
                solo_union=int((initial | other).sum()),
                novel=int((joint & ~(initial | other)).sum()),
                common_lost=int((initial & other & ~joint).sum()),
                distinct=sum(
                    rows[d + "2"][i] not in (rows[d + "4"][i], rows["original"][i]) for i in ids
                ),
            )
            check(new[d]["common_lost"] == 0, "lost a common correct answer")
        check(
            all(
                np.array_equal(v[:, 1], local["original"][:, 1])
                for k, v in local.items()
                if k != "reference"
            ),
            "intent drift",
        )
        report[part] = dict(
            results={k: simple(v) for k, v in local.items()}, paired=contrasts, composition=new
        )
        print(part, {k: v["full"] for k, v in report[part]["results"].items()}, new)
    write(out / "results.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for name, fn, args in [
        ("predict", predict, "binary data base trained out"),
        ("assess", assess, "data settings blind out"),
    ]:
        cmd = sub.add_parser(name)
        cmd.set_defaults(fn=fn)
        for arg in args.split():
            cmd.add_argument(arg, type=Path)
        if name == "predict":
            cmd.add_argument("--settings", type=Path)
        else:
            cmd.add_argument("--reference", type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
