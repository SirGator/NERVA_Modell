"""Frozen 36-way retrieval. The identities and the gallery never enter the learner."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

import numpy as np
from observatory import journal
from .debian import ALPHABET, VIEWS, verify
from .native import BINARY, process

EXPOSED = ALPHABET[:18]
ARMS = ("frozen", "paired", "shifted", "separate")


def read(folder):
    verify(folder)
    rows = list(map(json.loads, (folder / "journal.jsonl").read_text().splitlines()))
    index = {(r["view"], r["letter"]): r["frames"] for r in rows}
    keys = {(v, c) for v in VIEWS for c in ALPHABET}
    if set(index) != keys or len(rows) != len(keys):
        raise ValueError("unbalanced acquisition")
    for v in VIEWS:
        empty, shown = zip(*(index[v, c] for c in ALPHABET))
        if len(set(empty)) != 1 or len(set(shown)) != len(ALPHABET) or empty[0] in shown:
            raise ValueError("unstable control or collapsed images")
    return index


def normalized(values):
    norm = np.linalg.norm(values, axis=1, keepdims=True)
    return values / np.where(norm == 0, 1, norm)


def score(arm, codes):
    def matrix(view):
        return normalized(np.array([codes[view, c] for c in ALPHABET], dtype=float))

    gallery = matrix("base")
    for view in VIEWS:
        if view == "base":
            continue
        scores = matrix(view) @ gallery.T
        for i, c in enumerate(ALPHABET):
            same = scores[i, i]
            runner = max(np.delete(scores[i], i))
            gap = same - runner
            yield dict(arm=arm, view=view, letter=c, seen=int(c in EXPOSED), correct=int(gap > 1e-10),
                       same=round(same, 8), other=round(runner, 8), margin=round(gap, 8))


def represent(send, bursts, arm, partners=None):
    for c in EXPOSED:
        send("onset", input=bursts["base", c], threshold=.99, plastic=True)
    for view in ("zoom", "font"):
        for i, c in enumerate(EXPOSED):
            partner = EXPOSED[(i+1) % len(EXPOSED)] if arm == "shifted" else c
            if partners is not None:
                partner = partners[i]
            send("onset", input=bursts["base", c], threshold=.75, plastic=arm != "frozen")
            if arm == "separate":
                send("onset", input=bursts[view, partner], threshold=.75, plastic=True)
            else:
                send("follow", input=bursts[view, partner], plastic=arm != "frozen")
    return {k: send("probe", input=burst)["activation"] for k, burst in bursts.items()}


def legacy_codes(folder, legacy, frames):
    meta = json.loads((legacy / "meta.json").read_text())
    if (meta["inputs"] != journal.fingerprint(folder / "meta.json") or
            meta["output"] != journal.fingerprint(legacy / "motor.jsonl")):
        raise ValueError("changed legacy recording")
    rows = list(map(json.loads, (legacy / "motor.jsonl").read_text().splitlines()))
    motor = {r["frame"]: np.array(r["motor"], float) for r in rows}
    return {k: motor[b] - motor[a] for k, (a, b) in frames.items()}


def experiment(folder, legacy, output):
    index = read(folder)
    output.mkdir(mode=0o700)
    binary = output / "observer"
    shutil.copy2(BINARY, binary)
    meta = dict(archive=journal.fingerprint(folder / "meta.json"), binary=journal.fingerprint(binary),
                legacy=journal.fingerprint(legacy / "meta.json"), states={})
    with TemporaryDirectory() as work:
        tmp = Path(work)
        with process(binary, folder, tmp) as send:
            bursts = {k: send("encode", frames=v)["burst"] for k, v in index.items()}
        fixed = {k: [v.get(str(i), 0) for i in range(2048)] for k, v in bursts.items()}
        results = list(score("receptors", fixed))
        results.extend(score("H275", legacy_codes(folder, legacy, index)))
        for arm in ARMS:
            with process(binary, folder, tmp) as send:
                codes = represent(send, bursts, arm)
                state = output / f"{arm}.json"
                meta["states"][arm] = dict(info=send("save", path=str(state)), sha=journal.fingerprint(state))
                results.extend(score(arm, codes))
    with (output / "retrieval.csv").open("x") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    meta["results"] = journal.fingerprint(output / "retrieval.csv")
    journal.store(output / "meta.json", meta)
    for arm in ("H275", "receptors", *ARMS):
        print(arm, *(tuple(sum(r["correct"] for r in results if
              (r["arm"], r["view"], r["seen"]) == (arm, view, seen)) for seen in (1, 0))
              for view in VIEWS if view != "base"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "legacy", "output"):
        parser.add_argument(name, type=Path)
    experiment(**vars(parser.parse_args()))
