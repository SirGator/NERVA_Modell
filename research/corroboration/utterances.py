"""Audit the same 1,024 writer paths before and after independent motor revisions."""

import argparse
from pathlib import Path
import numpy as np
from answer_memory import casing, corpus
from capability_lab.choice import selection
from capability_lab.experiment import read, check, save
from capability_lab.joint import cue, NAMES, YEARS
from .active import target
from .writeback import SEEDS
from .evaluate import read as load, write


def table(folder):
    rules = load(folder / "case.json")
    lookup = {}
    for w in load(folder / "sentences.json")["responses"]:
        key = tuple(map(int, w["key"].split("-")))
        check(key not in lookup, "duplicate utterance")
        t, _ = casing.apply(w, rules)
        i, p, q = key
        check(
            not cue(i, p, q).target and NAMES[p] in t and YEARS[q] in t, "missing selected effect"
        )
        lookup[key] = (w["sentence"], t)
    check(len(lookup) == 1024, "incomplete writer paths")
    return lookup


def run(folder, memory, out):
    emit = table(folder)
    rows = []
    for a, b in zip(SEEDS[::2], SEEDS[1::2], strict=True):
        states = [read(memory / "returns" / f"{seed}.json.gz")["arms"] for seed in (a, b)]
        for side in range(2):
            goals = [target(seed, side)[0] for seed in (a, b)]
            pairs = list(zip(*goals, strict=True))
            for mode, branch, trial in [
                ("before", side, 0),
                ("late", side, 1),
                ("broad", side, 2),
                ("echo", 2, 1),
            ]:
                choices = [selection(s[branch]["motor"][trial]) for s in states]
                metrics = []
                for i, (p, q) in enumerate(zip(*choices, strict=True)):
                    raw, t = emit[i, p, q] if min(p, q) >= 0 else ("", "")
                    reference = cue(i, *pairs[i], label=True).target
                    right = (int(p), int(q)) == pairs[i]
                    metrics.append(
                        [
                            int(right),
                            int(corpus.words(raw) == corpus.words(reference)),
                            int(corpus.words(t) == corpus.words(reference)),
                            int(not t),
                        ]
                    )
                rows.append(dict(mode=mode, seed=a, side=side, scores=metrics))
    save(out / "sentence_cases.json.gz", rows)
    scores = {}
    for mode in ("before", "late", "broad", "echo"):
        arr = np.array([r["scores"] for r in rows if r["mode"] == mode])
        check(
            arr.shape == (32, 256, 4) and np.array_equal(arr[:, :, 0], arr[:, :, 2]),
            "sentence audit",
        )
        scores[mode] = dict(
            zip(("facts", "raw", "corrected", "empty"), map(int, arr.sum((0, 1))), strict=True)
        )
    write(out / "sentences.json", dict(n=8192, scores=scores))
    print(scores)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "memory", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
