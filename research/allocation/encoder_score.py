"""Audit the restored supervised reference on the same saved questions."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, signature
from corroboration.evaluate import read, write
from .corpus import partition, sample, strict
from .assessment import evaluate


def run(root, blind, qwen, encoder, out):
    inputs, _, truth = partition(root, "test", True)
    groups = {q.key: q.group for q in inputs}
    saved = read(blind / "predictions.json")
    german = read(encoder / "classification.json")
    check(
        german["inputs"] == saved["inputs"] == signature([(q.key, q.text) for q in inputs])
        and set(german["predictions"]) == set(groups)
        and saved["official"] == list(groups)
        and saved["strict"] == [q.key for q in strict(root)]
        and saved["sample"] == [q.key for q in sample(root)],
        "mismatched queries",
    )
    report = {}
    for split in ("official", "strict", "sample"):
        outputs = {"best": saved["predictions"]["best"], "gelectra": german["predictions"]}
        if split == "sample" and qwen is not None:
            outputs.update(read(qwen / "qwen.json"))
        r = evaluate(
            saved[split], truth, groups, outputs, [("best", m) for m in outputs if m != "best"]
        )
        print(
            split,
            r["n"],
            {k: t["correct"] for k, t in r["metrics"].items()},
            r["paired"]["best-gelectra"],
        )
        report[split] = r
    write(out / "report.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("blind", type=Path)
    p.add_argument(
        "qwen", type=Path, nargs="?", help="optional evaluated local reference directory"
    )
    p.add_argument("encoder", type=Path)
    p.add_argument("out", type=Path)
    run(**vars(p.parse_args()))
