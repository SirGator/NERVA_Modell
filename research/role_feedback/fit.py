"""Learn the forward role channels and three independent classifiers of role patterns."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from allocation.corpus import Utterance
from capability_lab.choice import call
from capability_lab.experiment import check, signature, read, save
from corroboration.evaluate import write
from role_memory.train import fold_predictions
from role_memory.signals import train_job, vocabulary
from .context import classifier
from .corpus import training

ROLE = ("near", "joint", "sequence")
VIEW = ("typed", "generic", "roles")


def describe(lines, spans, roles, view, shift=0):
    """Single opaque alphanumeric symbols remain indivisible in the shared word encoder."""
    check(view in VIEW and len(roles) < 254, "representation")
    markers = {r: chr(0x3400 + (j + shift) % len(roles)) for j, r in enumerate(roles)}
    general = chr(0x34FE)
    out = []
    for q, groups in zip(lines, spans, strict=True):
        tokens = []
        end = 0
        for a, b, r in groups:
            check(end <= a < b <= len(q.terms), "nonlinear segmentation")
            if view != "roles":
                tokens.extend(q.terms[end:a])
            tokens.append(general if view == "generic" else markers[r])
            end = b
        if view != "roles":
            tokens.extend(q.terms[end:])
        out.append(Utterance(q.key, " ".join(tokens)))
    return out


def summary(model):
    return dict(
        digest=signature(model),
        inputs=len(model["state"]["rows"]),
        contacts=sum(len(v) for v in model["state"]["rows"]),
    )


def forward(args):
    binary, data, context, out, mode = args
    lines, intents, roles, truth = training(data)
    c = fold_predictions(context, lines)
    vocab = vocabulary(lines, c, mode, 1 + 2 * len(roles))
    req = train_job(lines, c, truth, roles, vocab, mode)
    print(mode, "inputs", len(vocab), "words", len(req["lessons"]), flush=True)
    (r,) = call(binary, "allocate", [req])
    model = dict(
        state=r["state"],
        vocab=vocab,
        mode=mode,
        names=roles,
        intents=intents,
        course=signature(req),
    )
    save(out / (mode + ".json.gz"), model)
    print(mode, "fitted", flush=True)
    return mode, summary(model)


def run(binary, data, context, out, previous=None):
    if previous is None:
        with ProcessPoolExecutor(max_workers=2) as pool:
            info = dict(pool.map(forward, [(binary, data, context, out, mode) for mode in ROLE]))
    else:
        info = {}
        for mode in ROLE:
            model = read(previous / (mode + ".json.gz"))
            info[mode] = summary(model)
            save(out / (mode + ".json.gz"), model)
    lines, intents, roles, truth = training(data)
    base = read(context / "best.json.gz")
    check(base["mode"] == "D" and base["names"] == intents, "base categories")
    info["best"] = summary(base)
    save(out / "best.json.gz", base)
    check(
        all(not any(0x3400 <= ord(ch) <= 0x34FE for ch in q.text) for q in lines),
        "reserved character",
    )
    spans = [truth[q.key][1] for q in lines]
    for view in VIEW:
        items = describe(lines, spans, roles, view)
        model = classifier(binary, items, intents, {k: y for k, (y, _) in truth.items()})
        info[view] = summary(model)
        save(out / (view + ".json.gz"), model)
        print(view, info[view], flush=True)
    write(
        out / "readers.json",
        dict(
            files=info, roles=roles, intents=intents, corpus="mtop" if data.is_file() else "massive"
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "context", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--previous", type=Path)
    run(**vars(p.parse_args()))
