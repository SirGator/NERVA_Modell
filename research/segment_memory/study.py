"""Choose on development only. Separate prediction, comparison and scoring."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, signature, read, save
from corroboration.evaluate import read as load, write
from role_feedback.corpus import fingerprint, sample
from .expand import initial, plain, lookup, THRESHOLDS, Reader, VIEWS
from .task import outer, spec
from .trees import annotated


def priority(r):
    return -r["correct"], abs(r["cutoff"]), -r["cutoff"]


def select(binary, data, base, trained, settings, inside, out):
    lines, _, truth = annotated(data, "eval")
    answers, _, names = outer(binary, base, trained, settings, lines, "mtop")
    states = initial(lines, answers, names)

    def score(method, trees, cutoff=0):
        hits = sum(t == truth[q.key] for q, t in zip(lines, trees, strict=True))
        return dict(method=method, cutoff=cutoff, correct=hits)

    best = [score("plain", plain(states)), score("lookup", lookup(inside, states))]
    grid = {}
    for view in VIEWS:
        reader = Reader(binary, inside, view)
        grid[view] = [score(view, reader.decode(states, k), k) for k in THRESHOLDS]
        best.append(min(grid[view], key=priority))
    chosen = max(best, key=lambda r: r["correct"])
    write(
        out / "tree_choice.json",
        dict(
            inputs=spec(inside, settings),
            grid=grid,
            selected={r["method"]: r for r in best},
            chosen=chosen,
        ),
    )
    print("development", len(lines), best, chosen)


def predict(binary, data, settings, blind, inside, policy, out):
    lines, truth, _ = sample(data, "test")
    doc = read(blind / "answers.json.gz")
    check(
        doc["inputs"] == fingerprint(lines)
        and truth is None
        and doc["selection"] == signature(load(settings / "selection.json")),
        "different samples",
    )
    config = load(policy / "tree_choice.json")
    check(config["inputs"] == spec(inside, settings), "different policy")
    old = initial(lines, doc["rows"]["original"], doc["names"])
    states = initial(lines, doc["rows"]["chosen"], doc["names"])
    outputs = dict(original=plain(old), plain=plain(states), lookup=lookup(inside, states))
    for mode in VIEWS:
        outputs[mode] = Reader(binary, inside, mode).decode(
            states, config["selected"][mode]["cutoff"]
        )
    outputs["chosen"] = outputs[config["chosen"]["method"]]
    save(
        out / "trees.json.gz",
        dict(inputs=doc["inputs"], selection=signature(config), outputs=outputs),
    )
    print("sealed", len(lines), list(outputs))


def compare(binary, data, inside, policy, reference, out):
    lines, truth, _ = sample(data, "test")
    config = load(policy / "tree_choice.json")
    ref = read(reference / "reference.json.gz")
    check(
        ref["inputs"] == fingerprint(lines)
        and truth is None
        and config["inputs"]["training"] == signature(load(inside / "training.json")),
        "reference",
    )
    states = initial(lines, ref["answers"], ref["intents"])
    outputs = dict(
        external=plain(states),
        hybrid=Reader(binary, inside, "full").decode(states, config["selected"]["full"]["cutoff"]),
    )
    save(
        out / "external.json.gz",
        dict(inputs=ref["inputs"], selection=signature(config), outputs=outputs),
    )
    print("comparison", len(lines))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for name, fn, args in [
        ("select", select, "binary data base trained settings inside out"),
        ("predict", predict, "binary data settings blind inside policy out"),
        ("compare", compare, "binary data inside policy reference out"),
    ]:
        cmd = sub.add_parser(name)
        cmd.set_defaults(fn=fn)
        for arg in args.split():
            cmd.add_argument(arg, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
