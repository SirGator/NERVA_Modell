"""Recompute checks for the LR-0075 temporal archive, then compare optional fresh native results."""

import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from neural_scaling.metrics import read
from neural_scaling.runner import digest, load

from . import pairing, study, transfer
from .analysis import DEN, evaluate

BASE = study.HERE / "results"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def compare_hashes(reference, actual):
    def hashes(rows):
        result = {r["id"]: (r["request_sha"], r["output_sha"]) for r in rows}
        require(len(result) == len(rows), "duplicate session identifiers")
        return result

    expected = hashes(reference)
    observed = hashes(actual)
    require(expected.keys() == observed.keys(), "different session IDs")
    for key in expected:
        require(observed[key] == expected[key], f"native replay differs at {key}")
    print(len(observed), "request and output hash pairs match")


def validate_tables():
    runs = read(BASE / "runs.csv.gz")
    require(len(read(BASE / "images.csv.gz")) == 18 * len(runs), "image count")
    require(len(read(BASE / "trials.csv.gz")) == 16 * len(runs), "trial count")
    migration = load(BASE / "migration.json")
    fingerprint = digest([[r["id"], r["request_sha"], r["output_sha"]] for r in runs])
    require(fingerprint == migration["before_sha256"] == migration["after_sha256"], "migration fingerprint")
    manifest = load(BASE / "manifest.json.gz")
    for cohort in study.SAMPLES:
        specs = study.design(cohort)
        subset = [r for r in runs if r["cohort"] == cohort]
        require(
            manifest[cohort]["specs"] == specs and [s["id"] for s in specs] == [r["id"] for r in subset],
            "design",
        )
        for r in subset:
            for k in (*DEN, "lead", "seed", "family"):
                r[k] = int(r[k])
        summary, effects, gate = evaluate(cohort, subset)
        require(load(BASE / "gates.json")[cohort] == gate, "E09b gates")
        for name, rows in (("summary", summary), ("effects", effects)):
            archived = [r for r in read(BASE / (name + ".csv")) if r["cohort"] == cohort]
            for ref, row in zip(archived, rows, strict=True):
                require(all(s == ("" if row[k] is None else str(row[k])) for k, s in ref.items()), name)
    rows = read(BASE / "pairing_trials.csv.gz")
    for row in rows:
        for k, v in row.items():
            if k not in ("cohort", "arm") and v and not k.startswith(("start_", "end_")):
                row[k] = int(v)
    summary, effects, gates = pairing.analyze(rows)
    require(load(BASE / "pairing_gates.json") == gates, "E09c gates")
    for name, data in (("pairing", summary), ("pairing_effects", effects)):
        for ref, row in zip(read(BASE / (name + ".csv")), data, strict=True):
            require(all(s == str(row[k]) for k, s in ref.items()), name)
    meta = load(BASE / "transfer_manifest.json.gz")
    require(
        study.checksum(BASE / "transfer_weights.csv") == meta["check"]["weights_sha"], "transfer weights"
    )
    rows = read(BASE / "transfer.csv")
    require(len(rows) == len(transfer.KEYS) * len(transfer.GAPS), "transfer count")
    for r in rows:
        require(int(r["observed"]) == int(r["xy"] == "2" and r["yx"] == "3"), "active output sets")
    for gap, checks in load(BASE / "transfer_gates.json").items():
        subset = [r for r in rows if r["gap_us"] == gap]
        require(
            sorted((int(r["seed"]), int(r["first"])) for r in subset) == list(transfer.KEYS), "missing keys"
        )
        for p, y, label in (
            (1, 1, "correct_positive"),
            (0, 0, "correct_negative"),
            (1, 0, "false_positive"),
            (0, 1, "false_negative"),
        ):
            require(
                sum(int(r["predicted"]) == p and int(r["observed"]) == y for r in subset) == checks[label],
                label,
            )
    print("E09b–d session tables and criteria verified.")


def smoke():
    with TemporaryDirectory() as d:
        specs = [s for s in study.design("confirm") if s["seed"] == 701 and s["family"] == 81]
        folder = Path(d) / "smoke"
        study.stage(folder, specs, 2)
        replay = [{"id": s["id"], **load(folder / (s["id"] + ".json.gz"))} for s in specs]
        compare_hashes(read(BASE / "runs.csv.gz")[: len(specs)], replay)
        study.lab.BIN = study.lab.LAB / "target/release/examples/temporal_pairing"
        trials = []
        for first, arm in product(range(2), pairing.ARMS):
            _, records = pairing.run_seed(folder, "confirm", 1001, first, arm)
            trials.extend(records)
        compare_hashes(read(BASE / "pairing_runs.csv.gz")[: len(trials)], trials)


def validate_fresh(replay):
    for name in ("runs", "pairing_runs", "transfer_train_runs", "transfer_check_runs"):
        compare_hashes(*(read(p / (name + ".csv.gz")) for p in (BASE, replay)))
    for name in ("gates.json", "pairing_gates.json", "transfer_gates.json"):
        require(load(BASE / name) == load(replay / name), name)
    for name in (
        "images.csv.gz",
        "trials.csv.gz",
        "summary.csv",
        "effects.csv",
        "pairing.csv",
        "pairing_effects.csv",
        "pairing_trials.csv.gz",
        "trajectory.csv.gz",
        "transfer_weights.csv",
        "transfer.csv",
    ):
        require(digest(read(BASE / name)) == digest(read(replay / name)), name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path)
    opt = parser.parse_args()
    validate_tables()
    if opt.replay:
        validate_fresh(opt.replay)
    else:
        smoke()
