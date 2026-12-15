"""Audit the physical drive separately from response overlap on Debian."""
import argparse
from pathlib import Path

from neural_scaling import runner as lab
from .analysis import require
from .effects import read
from .study import BANK, NOVEL, VIEWS, design, request
from .tables import write


def measure(job, out, ids):
    positive = [[max(0., row[p]) for p in job["ports"]] for row in out["currents"]]
    require(len(positive) == 12, "missing projection")
    dose = sum(sum(row) for row in positive[:2])
    removed = sum(sum(row[::4]) for row in positive[:2])
    metrics = dict(dose=dose, removed=removed, equal_move=int(positive[:2] == positive[4:6]),
                   equal_novel_move=int(positive[6:8] == positive[10:12]))
    # Robust requires the same cell to survive dropout *and* the unseen view.
    hits = {stage: {} for stage in VIEWS}
    for (stage, tag), event in zip(ids, out["events"], strict=True):
        if stage in hits:
            hits[stage][tag] = {j for t, j in event["spikes"] if j not in job["ports"]}
    return metrics, hits


def audit(raw, folder):
    runs = {r["id"]: r for r in read(folder / "runs.csv.gz")}
    cells = {r["id"]: r for r in read(folder / "trajectories.csv.gz")}
    banks = [lab.load(BANK), lab.load(NOVEL)]
    rows = []
    for spec in design("debian"):
        key = spec["id"]
        record = lab.load(raw / "debian" / (key + ".json.gz"))
        job, tags = request(spec, banks)
        require(lab.digest(record["result"]) == runs[key]["output_sha"]
                and lab.digest(job) == runs[key]["request_sha"], "unmatched trial")
        metrics, hits = measure(job, record["result"], tags)
        for stage, view in hits.items():
            for k, other in (("a", "b"), ("b", "a")):
                only = sum(1 << j for j in view[k] - view[other])
                for level in ("held", "robust"):
                    count = (int(cells[key][level + "_" + k], 16) & only).bit_count()
                    if level == "held":
                        require(count == int(runs[key][stage + "_" + k]), "transfer identity")
                    else:
                        metrics[stage + "_" + k] = count
            metrics[stage + "_joint"] = int(bool(metrics[stage + "_a"] and metrics[stage + "_b"]))
        rows.append(dict(**spec, **metrics))
    write(folder / "transfer.csv", rows)
    print("Debian transfer checked", len(rows), "sessions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    audit(args.raw, args.folder)
