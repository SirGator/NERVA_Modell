"""Train only on the official training split, test with no labels, verify both rails."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.choice import call
from capability_lab.experiment import check, signature, save
from corroboration.evaluate import read, write
from .corpus import partition, sample, strict
from .features import choose, course, counts, encode, vocabulary


def verify(state, queries, data):
    table = np.zeros((len(state["rows"]), state["outputs"]), dtype=np.float32)
    for i, entries in enumerate(state["rows"]):
        for j, w in entries:
            table[i, j] = w
    actual = np.array(data["currents"], dtype=np.float32)
    signal = np.stack([np.add.accumulate(table[x], axis=0, dtype=np.float32)[-1] for x in queries])
    check(np.array_equal(signal, actual), "different native currents")
    rank = np.sort(signal, axis=1)
    unique = rank[:, -1] - rank[:, -2] > np.float32(1e-6) * np.maximum(1, np.abs(rank[:, -1]))
    winner = np.where(unique, signal.argmax(1), -1)
    check(winner.tolist() == [-1 if j is None else j for j in data["choices"]], "different winner")


def record(binary, inputs, labels, probes, spec):
    mode = spec["mode"]
    vocab = vocabulary(inputs, mode)
    job = course(inputs, labels, vocab, mode, spec["rule"], spec["epoch"])
    job.update(save=spec["readout"] == "mean", probes=[], checkpoints=[])
    (result,) = call(binary, "allocate", [job])
    state = result["state"]
    check(len(state["rows"]) == len(vocab), "wrong inputs")
    features = encode(probes, vocab, mode)
    commands = [dict(op="probe", state=state, probes=x) for x in (features, features[::-1])]
    data, back = call(binary, "allocate", commands)
    check(all(data[k] == v[::-1] for k, v in back.items()), "presentation-order effect")
    verify(state, features, data)
    extra = counts(job["lessons"], features, len(vocab), 60)
    return (
        dict(vocabulary=vocab, mode=mode, state=state, configuration=spec, training=signature(job)),
        data,
        extra,
    )


def run(binary, root, tuned, out):
    inputs, names, y = partition(root, "train", True)
    probes, lookup, empty = partition(root, "test")
    check(names == lookup and empty is None, "test exposure")
    dev = read(tuned / "selection.json")
    check(dev["winner"] == choose(dev["arms"]) and len(dev["arms"]) == 48, "selection")
    candidates = dict(
        best=dev["winner"], words=dict(mode="W", rule="margin", epoch=8, readout="mean")
    )
    decisions = {}
    ids = [q.key for q in probes]
    charges = {}
    for name, spec in candidates.items():
        model, data, bayes = record(binary, inputs, y, probes, spec)
        model["names"] = names
        save(out / (name + ".json.gz"), model)
        save(out / (name + "_signals.json.gz"), data)
        weights = model["state"]["rows"]
        charges[name] = dict(
            inputs=len(weights), pairs=sum(map(len, weights)), signature=signature(model)
        )
        for kind, bits in ((name, data["choices"]), ("bayes_" + name, bayes)):
            decisions[kind] = dict(zip(ids, bits, strict=True))
        print(name, charges[name], flush=True)
    write(
        out / "predictions.json",
        dict(
            models=charges,
            inputs=signature([(q.key, q.text) for q in probes]),
            official=ids,
            strict=[q.key for q in strict(root)],
            sample=[q.key for q in sample(root)],
            predictions=decisions,
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "tuned", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
