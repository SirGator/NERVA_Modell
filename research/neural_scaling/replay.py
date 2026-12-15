"""Re-run an archived set of physical trials and verify all native outputs."""

import argparse
from hashlib import sha256
from pathlib import Path

from .run_small import sanity
from .runner import ROOT, digest, load, save, stage

SERIES = (
    "small",
    "duplicate",
    "pilot",
    "calibration",
    "controls",
    "matrix",
    "contrasts",
    "confirm",
    "replicate",
    "regions",
    "debian",
    "width",
    "diagnosis",
)
MACHINE = ("debian", "width")


def confirm(directory, expected):
    inputs = load(directory / "manifest.json")["specs"]
    data = {}
    for spec in inputs:
        key = spec["id"]
        record = load(directory / (key + ".json.gz"))
        if record["spec"] != spec or record["output_sha"] != digest(record["result"]):
            raise ValueError(f"{key} output mismatch")
        if "snapshot_sha" in record and (
            sha256((directory / (key + ".bin")).read_bytes()).hexdigest() != record["snapshot_sha"]
        ):
            raise ValueError(f"{key} checkpoint mismatch")
        data[key] = {
            k: record[k]
            for k in ("output_sha", "spikes_sha", "stimulus_sha", "schedule_sha", "snapshot_sha")
            if k in record
        }
        if expected is not None and data[key] != expected[key]:
            raise ValueError(f"{key} deterministic output changed")
    if expected is not None and len(expected) != len(data):
        raise ValueError("incomplete replay")
    return data


def rerun(folder, jobs, reference):
    bundle = load(reference)
    bank = load(ROOT / "results/bank.json.gz")
    for name in SERIES:
        item = bundle[name]
        inputs = bank if name in MACHINE else None
        if digest(inputs) != item["manifest"]["bank_sha"]:
            raise ValueError("mismatched Debian archive")
        directory = folder / name
        stage(directory, item["manifest"]["specs"], jobs, inputs)
        data = confirm(directory, item["expected"])
        if name == "small":
            sanity(directory)
        save(directory / "verified.json", {"verified": len(data), "sha": digest(data)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--manifest", type=Path, default=ROOT / "manifests/runs.json.gz")
    args = parser.parse_args()
    rerun(args.folder, args.workers, args.manifest)
