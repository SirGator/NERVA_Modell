"""Audit matched model-time intervals in two continued desktop experiments."""
import argparse
from itertools import islice
import json
from pathlib import Path

from . import audit_task, exploration, journal


def source(folder):
    meta = json.loads((folder / "meta.json").read_text())
    parent_path = Path(meta["parent"])
    parent = journal.validated(parent_path)
    if (meta.get("new_environment") or not parent.get("new_environment")
            or meta["parent_hash"] != journal.fingerprint(parent_path / "meta.json")
            or not parent.get("carried_model")):
        raise ValueError("expected a direct continuation of a model transfer")
    first = next(journal.entries(parent_path))
    return meta, (parent["carried_model"], first["image"], parent["native"]["offset"])


def measure(folder, through, chunk):
    meta = json.loads((folder / "meta.json").read_text())
    complete = bool(meta.get("completed")) and through == meta["observations"]
    audit = audit_task.audit(folder, through=None if complete else through)
    report = exploration.report([folder], chunk, live=not complete)
    full_chunks = through // chunk
    intervals = report["intervals"][:full_chunks]
    rows = iter(journal.entries(folder, partial=True))
    for interval in intervals:
        block = list(islice(rows, chunk))
        interval["motor_active"] = sum(any(row["motor"]) for row in block)
        interval["motor_spikes"] = sum(row["regions"][9][0] for row in block)
    if audit.get("active_outputs", 0) != sum(interval["active_windows"] for interval in intervals):
        raise ValueError("exploration and hardware audit disagree on sent actions")
    return dict(audit=audit, intervals=intervals)


def compare(control, adaptive, through, chunk):
    if chunk < 1 or through < chunk or through % chunk:
        raise ValueError("choose a positive prefix containing whole analysis intervals")
    base, base_origin = source(control)
    trial, trial_origin = source(adaptive)
    matched = ("config", "mode", "iso", "library", "display_awake",
               "motor_homeostasis_input_rate", "motor_homeostasis_current_limit",
               "motor_homeostasis_learning")
    if (base_origin != trial_origin or any(base.get(k) != trial.get(k) for k in matched)
            or base.get("motor_homeostasis_metaplasticity")
            or not trial.get("motor_homeostasis_metaplasticity")):
        raise ValueError("expected paired desktop arms differing in metaplasticity")
    ordinary, combined = (measure(folder, through, chunk) for folder in (control, adaptive))
    for left, right in zip(ordinary["intervals"], combined["intervals"], strict=True):
        if any(left[k] != right[k] for k in ("start_us", "end_us", "windows")):
            raise ValueError("paired model-time intervals differ")
    return dict(windows=through, source_checkpoint=base_origin[0], start_image=base_origin[1],
                control=ordinary, metaplasticity=combined)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("adaptive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--through", type=int, required=True)
    parser.add_argument("--chunk", type=int, default=200)
    args = parser.parse_args()
    journal.store(args.output, compare(args.control, args.adaptive, args.through, args.chunk))


if __name__ == "__main__":
    main()
