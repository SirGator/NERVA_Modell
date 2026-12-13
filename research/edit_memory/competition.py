"""Diagnostics with a fixed set of unanswered comparison questions."""

import argparse
from pathlib import Path

import numpy as np
from passage_memory import corpus as c
from document_memory import corpus as files
from . import activation, background, care, infer, native


def test(binary, gate, threshold, folder, data, old, report):
    config = infer.gate(gate, binary)
    cap = care.threshold(gate, threshold)
    inputs = files.read(folder / "test-inputs.json")
    labels = files.read(folder / "test-labels.json")
    keys = files.read(folder / "keys.json")
    addresses = [idx for idx, _ in inputs["lessons"]]
    vectors = np.load(folder / "vectors.npy", allow_pickle=False)
    q = inputs["queries"]
    questions = [keys[i] for i in q]
    reference = background.Background(data)
    # The best eight background keys for each query suffice for every prefix.
    pool = activation.Bank(reference.keys, reference.vectors)
    block = []
    for j in range(0, len(q), 64):
        dots = vectors[q[j : j + 64]].astype(np.float64) @ pool.matrix.T
        for row in dots:
            ids = np.argsort(-row, kind="stable")[:8]
            block.append(pool.addresses[ids])
    results = {}
    for size in (1, 8, 32, 128, len(addresses)):
        items = []
        for i, (idx, kind) in enumerate(labels):
            end = min((idx // size + 1) * size, len(addresses))
            start = end - size
            candidates = addresses[start:end]
            extra = block[i]
            small = activation.Bank(
                [keys[j] for j in candidates] + [pool.keys[j] for j in extra],
                np.concatenate([vectors[candidates], reference.vectors[extra]]),
            )
            event = small.retrieve([questions[i]], vectors[[q[i]]])[0]
            items.append((event, idx - start, kind))
        scores = native.score(binary, [e["x"] for e, _, _ in items], config["learned"]["weights"])
        if size == len(addresses):
            comparison = files.read(old / "large.json")["events"]
            c.check(
                all(
                    t["x"] == e["x"]
                    and t["mixed"] == e["mixed"]
                    and min(size, e["hybrid"]) == min(size, t["hybrid"])
                    for t, (e, _, _) in zip(comparison, items, strict=True)
                ),
                "different background",
            )
        rows = {}
        for name, cut in [("learned", config["learned"]["cut"]), ("care", cap)]:
            stats = {k: [0, 0, 0] for k in ("changed", "related", "unrelated", "same", "self")}
            for (event, target, kind), score in zip(items, scores, strict=True):
                value = background.decide(event, score, "learned", cut, size)
                stats[kind][0] += int(value == target)
                stats[kind][1] += int(value is not None)
                stats[kind][2] += 1
            rows[name] = stats
            print(
                size,
                name,
                stats["changed"][:2],
                stats["related"][1],
                stats["unrelated"][1],
                flush=True,
            )
        results[str(size)] = rows
    files.write(report, results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "gate", "threshold", "folder", "data", "old", "report"):
        p.add_argument(name, type=Path)
    test(**vars(p.parse_args()))
