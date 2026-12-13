"""Separate learned bindings of nonadjacent spans from subsequent nested parsing."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, signature, read, save
from corroboration.evaluate import read as load, write
from role_feedback.corpus import fingerprint, sample
from .expand import Reader, THRESHOLDS
from .joining import gaps, apply, MODES
from .study import priority
from .task import outer, spec
from .trees import annotated

ORDER = ("separate", *MODES, "always")


def setup(binary, settings, inside, policy, links):
    conf = load(policy / "tree_choice.json")
    check(
        conf["inputs"] == spec(inside, settings) and conf["chosen"]["method"] == "full",
        "expected full reader",
    )
    return (
        dict(policy=signature(conf), links=signature(load(links / "links.json"))),
        Reader(binary, inside, "full"),
        conf["chosen"]["cutoff"],
    )


def select(binary, data, base, trained, settings, inside, policy, links, out):
    inputs, reader, cut = setup(binary, settings, inside, policy, links)
    lines, _, truth = annotated(data, "eval")
    answers, _, names = outer(binary, base, trained, settings, lines, "mtop")
    grid = {}
    for mode in ORDER:
        values = gaps(binary, links, lines, answers, names, mode)
        grid[mode] = []
        for cutoff in THRESHOLDS if mode in MODES else [0.0]:
            states, _ = apply(lines, answers, names, values, cutoff)
            trees = reader.decode(states, cut)
            hits = sum(t == truth[q.key] for q, t in zip(lines, trees, strict=True))
            grid[mode].append(
                dict(
                    method=mode, cutoff=cutoff, correct=hits, joins=sum(v > cutoff for v in values)
                )
            )
    selected = {k: min(v, key=priority) for k, v in grid.items()}
    check(
        selected["separate"]["correct"] == load(policy / "tree_choice.json")["chosen"]["correct"],
        "different initial reader",
    )
    best = min(
        selected.values(), key=lambda r: (-r["correct"], r["joins"], ORDER.index(r["method"]))
    )
    write(out / "bindings.json", dict(inputs=inputs, grid=grid, selected=selected, chosen=best))
    print("development", selected, best)


def use(binary, settings, inside, policy, links, decision, lines, answers, names, all_modes=False):
    inputs, reader, cut = setup(binary, settings, inside, policy, links)
    config = load(decision / "bindings.json")
    check(config["inputs"] == inputs, "binding configuration mismatch")
    chosen = config["chosen"]["method"]
    trees = {}
    joins = {}
    layout = None
    for mode in ORDER if all_modes else [chosen]:
        threshold = config["selected"][mode]["cutoff"]
        values = gaps(binary, links, lines, answers, names, mode)
        states, groups = apply(lines, answers, names, values, threshold)
        trees[mode] = reader.decode(states, cut)
        joins[mode] = sum(v > threshold for v in values)
        if mode == chosen:
            layout = groups
    trees["chosen"] = trees[chosen]
    return trees, joins, layout


def predict(binary, data, settings, inside, policy, links, decision, source, out, reference=False):
    lines, truth, _ = sample(data, "test")
    fp = fingerprint(lines)
    check(truth is None, "test exposure")
    if reference:
        doc = read(source / "reference.json.gz")
        answers, names = doc["answers"], doc["intents"]
    else:
        doc = read(source / "answers.json.gz")
        check(doc["selection"] == signature(load(settings / "selection.json")), "changed words")
        answers, names = doc["rows"]["chosen"], doc["names"]
    check(doc["inputs"] == fp, "different text")
    trees, joins, layouts = use(
        binary, settings, inside, policy, links, decision, lines, answers, names, not reference
    )
    dest = "hybrid.json.gz" if reference else "bound.json.gz"
    save(
        out / dest,
        dict(
            inputs=fp,
            config=signature(load(decision / "bindings.json")),
            answers=trees,
            joins=joins,
            layout=layouts,
        ),
    )
    print("sealed", len(lines), joins)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for name, fn, args in [
        ("select", select, "binary data base trained settings inside policy links out"),
        ("predict", predict, "binary data settings inside policy links decision source out"),
    ]:
        cmd = sub.add_parser(name)
        cmd.set_defaults(fn=fn)
        for arg in args.split():
            cmd.add_argument(arg, type=Path)
        if name == "predict":
            cmd.add_argument("--reference", action="store_true")
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
