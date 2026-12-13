"""Only comparison questions enter this bank. It has no answer channel."""

import argparse
from collections import Counter
from pathlib import Path
import re
import numpy as np
from passage_memory import corpus as c
from document_memory import corpus as files
from . import activation, encoding as enc, native


def prepare(folder, out):
    indices = [idx for idx, _ in files.read(folder / "extra.json")]
    keys = files.read(folder / "keys.json")
    vectors = np.load(folder / "vectors.npy", allow_pickle=False)[indices]
    enc.valid(vectors)
    files.write(out / "background.json", [keys[i] for i in indices])
    np.save(out / "background.npy", vectors, allow_pickle=False)


class Background:
    def __init__(self, path):
        self.keys = files.read(path / "background.json")
        self.vectors = np.load(path / "background.npy", allow_pickle=False)
        self.frequency = Counter(w for k in self.keys for w in set(enc.WORD.findall(k)))
        c.check(
            len(self.keys) == len(set(self.keys)) == len(self.vectors) == 9000,
            "Falscher Vergleichsspeicher.",
        )
        enc.valid(self.vectors)

    def compatible(self, q, k):
        if re.findall(r"\d+", q) != re.findall(r"\d+", k):
            return False
        x, y = enc.WORD.findall(q), enc.WORD.findall(k)
        shared = False
        while x and y and x[-1] == y[-1]:
            shared = True
            x.pop()
            y.pop()
        start = 0
        while start < min(len(x), len(y)) and x[start] == y[start]:
            shared = True
            start += 1
        left, right = x[start:], y[start:]
        return not (shared and left and right and all(self.frequency[t] <= 1 for t in left + right))

    def combine(self, keys, vectors):
        active = set(keys)
        selected = [i for i, k in enumerate(self.keys) if k not in active]
        return activation.Bank(
            list(keys) + [self.keys[i] for i in selected],
            np.concatenate([vectors, self.vectors[selected]]),
        )


def decide(item, potential, rule, cut, active):
    if item["exact"] is not None:
        idx = item["exact"]
    else:
        idx = native.decide(dict(item, learned=potential), rule, cut)
    return idx if idx is not None and idx < active else None


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    prepare(**vars(p.parse_args()))
