"""Diagnostic only. Effects of small address sets on the already opened German test."""

import argparse
from pathlib import Path
import numpy as np
from document_memory import corpus as files
from . import activation, care, infer, native


def inspect(binary, gate, conservative, folder, out):
    inputs = files.read(folder / "test-inputs.json")
    labels = files.read(folder / "test-labels.json")
    queries = inputs["queries"]
    addresses = [j for j, _ in inputs["lessons"]]
    keys = files.read(folder / "keys.json")
    vectors = np.load(folder / "vectors.npy", allow_pickle=False)
    rules = infer.gate(gate, binary)
    cap = care.threshold(gate, conservative)
    data = {}
    for size in (1, 8, 32, 128, len(addresses)):
        items = []
        for start in range(0, len(addresses), size):
            end = min(start + size, len(addresses))
            first = end - size
            ids = addresses[first:end]
            ids_q = [
                i
                for i, (idx, kind) in enumerate(labels)
                if start <= idx < end and kind not in ("self", "same")
            ]
            q = [queries[i] for i in ids_q]
            events = activation.Bank([keys[j] for j in ids], vectors[ids]).retrieve(
                [keys[j] for j in q], vectors[q]
            )
            for i, event in zip(ids_q, events, strict=True):
                target, kind = labels[i]
                items.append((event, target - first, kind))
        values = native.score(binary, [e["x"] for e, _, _ in items], rules["learned"]["weights"])
        rows = {}
        for name in ("learned", "care", "both"):
            stats = {k: [0, 0, 0] for k in ("changed", "related", "unrelated")}
            for (event, target, kind), s in zip(items, values, strict=True):
                cutoff = rules["learned"]["cut"] if name == "learned" else cap
                adequate = s >= cutoff and (
                    name != "both"
                    or event["cos"] >= rules["cos"]["cut"]
                    and event["hybrid"] == event["semantic"]
                )
                stats[kind][0] += int(adequate and target == event["hybrid"])
                stats[kind][1] += int(adequate)
                stats[kind][2] += 1
            rows[name] = stats
            print(size, name, stats["changed"][:2], stats["related"][1], stats["unrelated"][1])
        data[str(size)] = rows
    files.write(out, data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "gate", "conservative", "folder", "out"):
        p.add_argument(name, type=Path)
    inspect(**vars(p.parse_args()))
