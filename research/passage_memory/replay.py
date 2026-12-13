"""Reproduce the Rust decisions on archived currents and held-out gate inputs."""
import argparse
import json
from pathlib import Path

import numpy as np

from . import corpus as c, evidence, native


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_passages(binary, base, results):
    test = c.read(base, "test")
    tokens = {r.prompt.context: None for r in test}
    for text in tokens:
        tokens[text] = c.words(text)
    for name in ("own", "semantic"):
        with np.load(results / (name + ".npz"), allow_pickle=False) as archive:
            ids, offsets, signals = (archive[key] for key in ("identity", "offsets", "currents"))
        c.check(ids.tolist() == [r.identity for r in test], "wrong question order")
        c.check(len(offsets) == len(test) + 1 and offsets[0] == 0 and
                offsets[-1] == len(signals), "incomplete currents")
        pieces = [signals[a:b] for a, b in zip(offsets[:-1], offsets[1:], strict=True)]
        for mode in ("full", "word", "no_inner"):
            expected = read(results / f"{name}-{mode}.json")
            c.check(len(expected) == len(test), "incomplete result")
            for start in range(0, len(test), 64):
                group = pieces[start:start + 64]
                for i, record in enumerate(native.select(binary, group, mode), start):
                    text = test[i].prompt.context
                    words = tokens[text]
                    c.check(len(words) == record["count"], "wrong word count")
                    a, b = words[record["start"]][1], words[record["end"]][2]
                    r = expected[i]
                    c.check((a, b, text[a:b], record["strength"], record["margin"]) ==
                            (r["start"], r["end"], r["answer"], r["strength"], r["margin"]),
                            f"decision mismatch at {name}/{mode}/{ids[i]}")
            print(name, mode, len(test), flush=True)


def check_gate(binary, results):
    data = read(results / "measurements.json")
    folds, inputs = data["fold"], data["inputs"]
    c.check(len(folds) == len(inputs) == len(set(data["identity"])) and
            set(folds) == set(range(5)), "invalid folds")
    for part in evidence.PARTS:
        scores = [None] * len(inputs)
        for fold in range(5):
            gate = read(results / f"{part}-{fold}.json")
            indices = [i for i, group in enumerate(folds) if group == fold]
            group = [inputs[i] for i in indices]
            for i, value in zip(indices, evidence.predict(binary, group, gate), strict=True):
                scores[i] = value
        c.check(scores == read(results / f"{part}-held.json"), f"score mismatch for {part}")
        print(part, len(scores), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("binary", "base", "passages", "gate"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    check_passages(args.binary, args.base, args.passages)
    check_gate(args.binary, args.gate)
