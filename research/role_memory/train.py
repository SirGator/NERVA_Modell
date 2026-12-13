"""Fit and select native readers using train and validation only."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import time
from capability_lab.choice import call
from capability_lab.experiment import read, save, signature, check
from corroboration.evaluate import write, read as load
from clarification.crossfit import probe
from clarification.policy import choose
from .corpus import alphabet, block, complete
from .signals import MODES, train_job, vocabulary, currents, extract


def fold_predictions(contexts, lines):
    folds = read(contexts / "contexts.json.gz")
    check([f["id"] for f in folds] == list(range(8)), "fold count")
    lookup = {k: c for f in folds for k, c in f["predictions"].items()}
    check(len(lookup) == len(lines) == sum(len(f["predictions"]) for f in folds), "overlap")
    return [lookup[q.key] for q in lines]


def base_choices(binary, base, lines, names):
    model = read(base / "best.json.gz")
    check(model["mode"] == "D" and model["names"] == names, "changed base")
    scores = probe(binary, model, lines)
    return [choose(v) for v in scores], signature([model["training"], names, model["state"]])


def fit(args):
    binary, data, contexts, out, mode = args
    start = time.monotonic()
    lines, intents, y = block(data, "train", True)
    teaching = fold_predictions(contexts, lines)
    names = alphabet(y)
    dev, more, d = block(data, "validation", True)
    first = load(out / "dev_context.json")
    check(more == intents and first["keys"] == [q.key for q in dev], "different labels")
    v = vocabulary(lines, teaching, mode, len(names) * 2 + 1)
    job = train_job(lines, teaching, y, names, v, mode)
    print(mode, len(v), len(job["lessons"]), round(time.monotonic() - start, 1), flush=True)
    (reply,) = call(binary, "allocate", [job])
    model = dict(
        state=reply["state"],
        vocab=v,
        mode=mode,
        names=names,
        intents=intents,
        course=signature(job),
        base=first["base"],
    )
    contacts = sum(len(row) for row in model["state"]["rows"])
    del job, reply
    scores, mat = currents(binary, model, dev, first["choices"])
    answers = extract(dev, first["choices"], names, scores, mat)
    save(out / (mode + ".json.gz"), model)
    result = dict(
        mode=mode,
        inputs=len(v),
        contacts=contacts,
        correct=complete(dev, answers, d),
        roles=sum(list(map(tuple, z[1])) == d[q.key][1] for q, z in zip(dev, answers, strict=True)),
        signature=signature(model),
    )
    print(mode, contacts, result["correct"], round(time.monotonic() - start, 1), flush=True)
    return result


def run(binary, data, base, contexts, out):
    dev, intents, _ = block(data, "validation")
    choices, binding = base_choices(binary, base, dev, intents)
    write(out / "dev_context.json", dict(choices=choices, keys=[q.key for q in dev], base=binding))
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(fit, [(binary, data, contexts, out, m) for m in MODES]))
    winner = max(results, key=lambda r: r["correct"])["mode"]
    write(out / "selection.json", dict(chosen=winner, results=results, base=binding))
    print(winner, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "base", "contexts", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
