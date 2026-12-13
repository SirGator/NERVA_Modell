"""Retrospective comparison of the recursive readout on the fixed candidate task."""

import argparse
import json
from pathlib import Path
import numpy as np
from document_memory import corpus as files
from passage_memory import corpus as c
from . import evaluate, native


def inspect(study, regression, reference, out):
    labels = files.read(study / "data/test-labels.json")
    predictions = files.read(regression / "predictions.json")
    address = {tuple(k): v for k, v in zip(labels, predictions, strict=True)}
    original = files.read(reference / "report.json")
    keys = files.read(reference / "key.json")
    groups = {}
    for i, r in enumerate(keys):
        question = (r["j"], r["role"])
        stored = files.read(reference / "answers" / f"{i:03d}.json")
        answer = json.loads(stored["reply"]["response"])["gleich"]
        c.check(
            type(answer) is bool and original["invalid"] == 0,
            "comparison requires valid reference replies",
        )
        choice = address[question]
        positive = r["role"] == "changed"
        truth = [
            (answer and r["hit"]) if positive else not answer,
            choice == r["j"] if positive else choice is None,
        ]
        groups.setdefault(r["j"], {})[r["role"]] = truth
    m = np.asarray([[row[k] for k in evaluate.TRANSFER] for row in groups.values()], dtype=float)
    c.check(
        len(groups) * 3 == len(keys) == original["n"]
        and m[:, :, 0].sum(axis=0).tolist() == original["results"]["qwen"]["totals"],
        "reference mismatch",
    )
    draws = np.random.default_rng(9503).integers(len(m), size=(2000, len(m)))
    result = dict(
        groups=len(m),
        totals=m.sum(axis=0).T.tolist(),
        source=native.digest(regression / "predictions.json"),
    )
    for name, w in (("utility", evaluate.WEIGHTS), ("micro", [1 / 3] * 3)):
        vector = (m * np.asarray(w)[None, :, None]).sum(axis=1)
        diff = vector[:, 1] - vector[:, 0]
        result[name] = dict(
            means=vector.mean(axis=0).tolist(),
            delta=float(diff.mean()),
            interval=evaluate.interval(diff[draws].mean(axis=1)),
        )
    files.write(out, result)
    print(result["totals"], result["utility"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("study", "regression", "reference", "out"):
        p.add_argument(name, type=Path)
    inspect(**vars(p.parse_args()))
