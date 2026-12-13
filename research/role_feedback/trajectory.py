"""Keep the original vocabulary and lesson order. Learn under the predicted path instead."""

import argparse
from pathlib import Path
from allocation.features import order
from capability_lab.experiment import check, save, signature
from capability_lab.choice import call
from corroboration.evaluate import write, read as load
from role_memory.corpus import encode
from role_memory.signals import addresses, recurrent, train_job
from role_memory.train import fold_predictions
from .circuit import model
from .fit import summary
from .corpus import training


def course(lines, contexts, truth, roles, vocab):
    m = 1 + 2 * len(roles)
    index = {f: i for i, f in enumerate(vocab)}
    sentences = []
    for q, c in zip(lines, contexts, strict=True):
        targets = encode(q, truth[q.key][1], roles)
        cues = addresses(q, c, "sequence", index)
        sentences.append(list(zip(cues, targets, strict=True)))
    return dict(
        op="trajectory",
        inputs=len(vocab),
        outputs=m,
        sentences=sentences,
        predecessors=[sorted(index[f] for f in recurrent(j)) for j in range(m + 1)],
        rounds=[order(lines, t) for t in range(8)],
    )


def run(binary, data, context, models, out):
    info = load(models / "readers.json")
    old = model(models, info, "sequence")
    lines, intents, roles, truth = training(data)
    first = fold_predictions(context, lines)
    vocab = old["vocab"]
    baseline = signature(train_job(lines, first, truth, roles, vocab, "sequence"))
    check(
        baseline == old["course"] and info["roles"] == roles and info["intents"] == intents,
        "changed instruction",
    )
    req = course(lines, first, truth, roles, vocab)
    del old
    print(len(vocab), len(lines), sum(len(s) for s in req["sentences"]), flush=True)
    (reply,) = call(binary, "allocate", [req])
    updated = dict(
        mode="sequence",
        state=reply["state"],
        vocab=vocab,
        intents=intents,
        names=roles,
        course=signature(req),
    )
    save(out / "trajectory.json.gz", updated)
    result = dict(model=summary(updated), base=signature(info), epochs=reply["stats"])
    write(out / "training.json", result)
    print(result, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "context", "models", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
