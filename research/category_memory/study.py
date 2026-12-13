"""Choose on development. Freeze flat and hierarchical predictions before scoring."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from role_feedback.corpus import fingerprint
from role_feedback.selection import matches
from segment_memory.expand import Reader
from segment_memory.joining import gaps, apply
from .features import READERS, dictionary
from .currents import observe, restore, combine

MATCHED = (2, -1)


def key(choice):
    return -choice["full"], choice["quarter"], abs(choice["offset"]), choice["offset"]


def choices(grid):
    best = {k: min(grid[k], key=key) for k in READERS}
    mode = max(READERS[:2], key=lambda k: best[k]["full"])
    return best, mode if best[mode]["quarter"] else "original"


def inputs(config, files):
    return dict(base=signature(config), networks=signature(files))


def select(binary, data, observed, groups, trained, out):
    lines, truth, rows, config, old = restore(data, observed, "eval", True)
    ids = [v[0] for v in rows]
    bank = dictionary(groups)
    files = load(trained / "readers.json")

    def grade(rows, j, k):
        full = sum(
            matches(q, a, truth, config["intents"]) for q, a in zip(lines, rows, strict=True)
        )
        return dict(quarter=j, offset=k, full=full)

    original = grade(rows, 0, 0)
    check(original["full"] == config["outer"]["hits"], "different development set")
    grid = {}
    for mode in READERS:
        values = observe(binary, trained, files, config, lines, ids, bank, mode)
        grid[mode] = [original]
        for j in range(1, 5):
            for k in (-2, -1, 0, 1):
                ans = combine(lines, ids, config, old, values, j, k)
                grid[mode].append(grade(ans, j, k))
        print(mode, [r["full"] for r in grid[mode]], min(grid[mode], key=key), flush=True)
    best, mode = choices(grid)
    result = dict(inputs=inputs(config, files), grid=grid, best=best, chosen=mode)
    write(out / "selection.json", result)
    print("choice", mode, best, flush=True)


def nested_outputs(binary, folder, lines, config, rows):
    reader = Reader(binary, folder, config["tree"]["method"])
    out = {}
    for k, answers in rows.items():
        name = config["intents"]
        values = gaps(binary, folder, lines, answers, name, config["links"]["method"])
        states, _ = apply(lines, answers, name, values, config["links"]["cutoff"])
        out[k] = reader.decode(states, config["tree"]["cutoff"])
    return out


def predict(binary, data, base, observed, groups, trained, settings, out):
    lines, truth, rows, config, old = restore(data, observed, "test")
    ids = [v[0] for v in rows]
    bank = dictionary(groups)
    files = load(trained / "readers.json")
    policy = load(settings / "selection.json")
    check(
        truth is None
        and policy["inputs"] == inputs(config, files)
        and choices(policy["grid"]) == (policy["best"], policy["chosen"]),
        "test route",
    )
    answers = dict(original=rows)
    for mode in READERS:
        values = observe(binary, trained, files, config, lines, ids, bank, mode)
        answers[mode] = combine(lines, ids, config, old, values, *MATCHED)
        setting = policy["best"][mode]
        j, k = setting["quarter"], setting["offset"]
        if mode in READERS[:2]:
            answers["best_" + mode] = combine(lines, ids, config, old, values, j, k) if j else rows
        print(mode, len(rows), flush=True)
    mode = policy["chosen"]
    answers["chosen"] = answers["best_" + mode] if mode != "original" else rows
    check(all([x[0] for x in result] == ids for result in answers.values()), "new intent")
    trees = {}
    if data.is_file():
        trees = nested_outputs(binary, base / "model", lines, config, answers)
        original = read(base / "joined/bound.json.gz")
        check(
            signature(trees["original"]) == signature(original["answers"]["chosen"]), "tree drift"
        )
    save(
        out / "answers.json.gz",
        dict(
            inputs=fingerprint(lines),
            selection=signature(policy),
            names=config["intents"],
            answers=answers,
            trees=trees,
        ),
    )
    print("sealed", config["corpus"], mode, len(answers), len(trees))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (select, "binary data observed groups trained out"),
        (predict, "binary data base observed groups trained settings out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for name in names.split():
            cmd.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
