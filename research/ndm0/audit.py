"""Reconstruct all native outputs from the tables and optionally compare a fresh replay."""

import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from neural_scaling import runner as lab

from .host import HERE
from .metrics import stage_metrics, write
from .study import LONG, STAGES, check, design, get


def read(path):
    with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as file:
        return list(csv.DictReader(file))


def restore(root):
    results = lab.load(root / "probes.json.gz")
    for row in read(root / "seconds.csv.gz"):
        name = f"{row.pop('series')}/{row.pop('seed')}-{row.pop('family')}-{row.pop('arm')}"
        for k, v in row.items():
            row[k] = (
                [int(x) if x != "-" else -1 for x in v] if k in ("actions", "effects") else int(v)
            )
        results[name].setdefault("windows", []).append(row)
    return results


def audit(root, repeat=None, evidence=None):
    records = restore(root)
    tables = defaultdict(list)
    checked = 0
    replayed = 0
    proof = []
    prev = None
    for stage in STAGES:
        file = root / (stage + ".json.gz")
        if stage in LONG and not file.exists():
            continue
        manifest = lab.load(file)
        specs = design(stage)
        check(manifest["jobs"] == specs and manifest["stage"] == stage, "invalid stored design")
        repeat_stage = repeat is not None and (repeat / stage).exists()
        if repeat_stage:
            check(not lab.load(repeat / stage / "failures.json"), "replay failure")
            check(lab.load(repeat / stage / "manifest.json.gz")["jobs"] == specs, "replay design")
        batch = {}
        for name, spec in specs.items():
            result = records.pop(stage + "/" + name)
            batch[name] = result
            checked += 1
            if stage in LONG:
                if prev:
                    check(result["windows"][: len(prev)] == prev, "short/long mismatch")
                prev = result["windows"]
            if repeat_stage:
                fresh = get(repeat / stage, name, spec)
                check(result == fresh["result"], "replay differs " + name)
                replayed += 1
                proof.append(
                    dict(series=stage, **spec, output_sha=fresh["output_sha"], **fresh["cost"])
                )
        stage_metrics(stage, batch, tables)
    check(not records, "unaccounted record")
    if repeat is not None:
        check(replayed, "no replay stage")
    with TemporaryDirectory() as temp:
        for name, data in tables.items():
            path = Path(temp) / name
            write(path.parent, name, data)
            check(read(path) == read(root / name), "table differs " + name)
    costs = read(root / "costs.csv")
    check(len(costs) == checked and all(r["exit"] == "0" for r in costs), "invalid cost table")
    if evidence is not None:
        check(checked == replayed, "full replay required for evidence")
        if evidence.exists():
            raise FileExistsError(evidence)
        write(evidence.parent, evidence.name, proof)
    print(checked, "native records reconstructed and checked,", replayed, "matched replays")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=HERE / "results")
    p.add_argument("--repeat", type=Path)
    p.add_argument("--evidence", type=Path)
    args = p.parse_args()
    audit(args.root, args.repeat, args.evidence)
