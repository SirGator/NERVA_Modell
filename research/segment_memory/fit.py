"""Matched forward and reversed courses using the native NERVA role learners."""

import argparse
from dataclasses import replace
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from allocation.corpus import draw
from capability_lab.choice import call
from capability_lab.experiment import check, save, signature
from corroboration.evaluate import write, read as load
from role_memory.signals import vocabulary, train_job
from role_memory.train import fold_predictions
from role_feedback.corpus import training
from role_feedback.fit import summary
from role_feedback.trajectory import course

DIRECTIONS = ("forward", "reverse")
MODES = ("joint", "sequence")


def flipped(q):
    # The reader uses terms and the example key only. Keep the original text
    # and offsets for display after restoring the order of the predicted spans.
    return replace(q, terms=q.terms[::-1])


def mirror(n, spans):
    check(all(0 <= a < b <= n for a, b, _ in spans), "illegal interval")
    return [(n - b, n - a, r) for a, b, r in reversed(spans)]


def teaching(lines, first, truth, roles, mode, structured):
    m = 1 + 2 * len(roles)
    vocab = vocabulary(lines, first, mode, m)
    rounds = [
        sorted(range(len(lines)), key=lambda i: draw(lines[i].key, 16001 + e)) for e in range(8)
    ]
    if structured and mode == "sequence":
        req = course(lines, first, truth, roles, vocab)
        req["rounds"] = rounds
    else:
        req = train_job(lines, first, truth, roles, vocab, mode)
        words = []
        pos = 0
        for line in lines:
            stop = pos + len(line.terms)
            words.append(range(pos, stop))
            pos = stop
        check(pos == len(req["lessons"]), "lesson count")
        req["rounds"] = [[t for i in order for t in words[i]] for order in rounds]
    return vocab, req


def train(args):
    binary, data, context, base, out, direction, mode = args
    lines, intents, roles, truth = training(data)
    first = fold_predictions(context, lines)
    info = load(base / "models/readers.json")
    check(intents == info["intents"] and roles == info["roles"], "different channels")
    if direction == "reverse":
        truth = {q.key: (truth[q.key][0], mirror(len(q.terms), truth[q.key][1])) for q in lines}
        lines = [flipped(q) for q in lines]
    structured = data.is_file()
    vocab, req = teaching(lines, first, truth, roles, mode, structured)
    check(len(vocab) == info["files"][mode]["inputs"], "unequal input capacity")
    tag = direction + "_" + mode
    print(tag, len(vocab), len(lines), flush=True)
    (answer,) = call(binary, "allocate", [req])
    net = dict(
        mode=mode,
        vocab=vocab,
        intents=intents,
        names=roles,
        state=answer["state"],
        course=signature(req),
    )
    save(out / (tag + ".json.gz"), net)
    totals = summary(net)
    print(tag, totals, flush=True)
    return tag, totals


def run(binary, data, context, base, out):
    info = load(base / "models/readers.json")
    config = load(base / "tuning/choice.json")
    check(
        (config["chosen"], info["corpus"])
        == (("new_fresh", "mtop") if data.is_file() else ("original", "massive")),
        "expected previous selection",
    )
    tasks = [(binary, data, context, base, out, d, m) for m in MODES for d in DIRECTIONS]
    with ProcessPoolExecutor(max_workers=2) as pool:
        files = dict(pool.map(train, tasks))
    write(out / "models.json", dict(files=files, info=signature(info), choice=signature(config)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "context", "base", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
