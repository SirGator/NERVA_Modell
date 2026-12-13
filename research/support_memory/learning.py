"""Supervised local readouts predicting correct output and unsupported output."""

import argparse
from collections import Counter
import random
from pathlib import Path
from capability_lab.choice import call
from capability_lab.experiment import check, signature
from corroboration.evaluate import write
from event_memory.network import save_net, load_net
from revision_memory.course import correct
from .readers import restore
from .corpus import labels
from .cues import MODES, WIDTH
from .encode import cues, metadata

TRAIN = ("second", "reviews_train", "wiki_train")


def outcomes(part, x, t, r, y):
    flags = []
    for q, c, s, g in zip(x, t, r, y, strict=True):
        if not g["present"]:
            flags.append("absent")
        elif part.startswith("wiki") or s["pick"] in correct("paragraph", q, c, g):
            flags.append("correct")
        else:
            flags.append("missed")
    return flags


def fit(binary, part, name, bits, targets, df):
    order = list(range(len(bits)))
    rng = random.Random(22003)
    passes = []
    for _ in range(4):
        rng.shuffle(order)
        passes.append(order.copy())
    job = dict(
        op="support", inputs=WIDTH, lessons=list(zip(bits, targets, strict=True)), rounds=passes
    )
    (reply,) = call(binary, "allocate", [job])
    check(reply["state"]["outputs"] == 2 and len(reply["state"]["rows"]) == WIDTH, "support shape")
    print(part, name, len(bits), reply["stats"][-1], flush=True)
    return dict(task=name, part=part, df=df, course=signature(job), width=WIDTH, **reply)


def train(binary, old, extra, data, reader, cache, part, names, out):
    check(part in TRAIN, "test data cannot be used for training")
    x, t, r = restore(old, extra, data, part, reader)
    meta = metadata(cache, part, x, t, r)
    y = labels(old, data, part, x)
    target = outcomes(part, x, t, r, y)
    print(part, Counter(target), flush=True)
    for k in names:
        model = fit(binary, part, k, cues(cache, part, k, meta), target, meta["df"])
        save_net(out, k, model)
        del model
    write(
        out / ("course_" + part + "_" + names[0] + ".json"),
        dict(
            counts=Counter(target), labels=signature(y), targets=signature(target), ids=meta["ids"]
        ),
    )


def probe(binary, model, bits):
    (reply,) = call(binary, "allocate", [dict(op="probe", state=model["state"], probes=bits)])
    check(
        len(reply["currents"]) == len(bits) and all(len(v) == 2 for v in reply["currents"]),
        "incomplete currents",
    )
    return reply["currents"]


def model_from(directory, name, part, df):
    net = load_net(directory, name)
    check(
        net["task"] == name and net["part"] == part and net["df"] == df and net["width"] == WIDTH,
        "wrong experience",
    )
    return net


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("binary", "old", "extra", "data", "reader", "cache", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("part", choices=TRAIN)
    p.add_argument("names", nargs="+", choices=MODES)
    train(**vars(p.parse_args()))
