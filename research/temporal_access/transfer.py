"""E09d. Keep new training endpoints separate from the preregistered binary predictions."""

import argparse
from datetime import UTC, datetime
from itertools import product
from pathlib import Path

from neural_scaling import runner as lab
from neural_scaling.metrics import csv_write, read

from . import pairing
from .study import HERE, checksum, manifest

KEYS = tuple(product(range(1201, 1233), (0, 1)))
GAPS = (1300, 2700)


def train(first):
    frames, tags = pairing.schedule(first, "paired")
    sequence = [(frame, tag) for frame, tag in zip(frames, tags, strict=True) if not frame["probe"]]
    return [f for f, _ in sequence], [t for _, t in sequence]


def run(folder, out, prediction, sha):
    test = prediction is not None
    stage = "check" if test else "train"
    target = folder / stage
    weights_file = out / "transfer_weights.csv"
    predictions = {}
    if test:
        original = lab.load(folder / "training.json")
        if checksum(weights_file) != original["weights_sha"] or sha != checksum(prediction):
            raise ValueError("unlocked data or predictions")
        for r in read(prediction):
            key = (int(r["seed"]), int(r["first"]))
            if key in predictions:
                raise ValueError("duplicate prediction")
            values = [int(r[f"gap_{gap}"]) for gap in GAPS]
            if not set(values) <= {0, 1}:
                raise ValueError("non-binary prediction")
            predictions[key] = values
        if set(predictions) != set(KEYS):
            raise ValueError("missing or extra predictions")
    target.mkdir(exist_ok=False, parents=True)
    out.mkdir(exist_ok=True, parents=True)
    metadata = manifest(1, KEYS, lab.LAB)
    metadata.update(
        build="cargo build --offline --locked --release --example temporal_pairing",
        stage=stage,
        steps={
            "train_frames": 32,
            "pause_frames": 10,
            "frame_us": 32000,
            "probe_gaps_us": GAPS if test else [],
        },
        study={
            p.name: checksum(p)
            for p in (
                HERE / "TRANSFER.md",
                HERE / "transfer.py",
                HERE / "pairing.py",
                lab.LAB / "examples/temporal_pairing.rs",
            )
        },
        started_utc=datetime.now(UTC).isoformat(),
    )
    if test:
        metadata.update(predictions_sha=sha, weights_sha=original["weights_sha"])
        if metadata["binary"] != original["binary"]:
            raise ValueError("binary changed between stages")
    lab.save(target / "manifest.json", metadata)
    records, weights, measurements = [], [], []
    for seed, first in KEYS:
        frames, tags = train(first)
        n = len(frames)
        key = f"{seed}-{first}"
        if test:
            for d, gap in product((0, 1), GAPS):
                frames.append({"pulses": pairing.cue(d, gap), "learn": False, "probe": True})
                tags.append(("quiet", d, gap))
        hits, end, record = pairing.session(
            target, key, pairing.initial(seed), pairing.DIFFERENTIAL, frames, tags
        )
        records.append(record)
        ident = {"seed": seed, "first": first}
        if not test:
            weights.append({**ident, **{f"end_{i}": w for i, w in enumerate(end)}})
            continue
        name = key + ".json.gz"
        prefix = lab.load(folder / "train" / name)
        actual = lab.load(target / name)
        if (
            prefix["output"] != actual["output"][:n]
            or prefix["request"]["frames"] != actual["request"]["frames"][:n]
        ):
            raise ValueError(f"training changed at {key}")
        for gap, predicted in zip(GAPS, predictions[seed, first], strict=True):
            observed = int(pairing.gap_pass(hits, gap))
            measurements.append(
                {
                    **ident,
                    "gap_us": gap,
                    "predicted": predicted,
                    "observed": observed,
                    "xy": "".join(map(str, sorted(hits["quiet", 0, gap]))),
                    "yx": "".join(map(str, sorted(hits["quiet", 1, gap]))),
                }
            )
    if metadata["binary"] != checksum(lab.BIN):
        raise RuntimeError("binary changed during stage")
    csv_write(out / f"transfer_{stage}_runs.csv.gz", records)
    if test:
        csv_write(out / "transfer.csv", measurements)
        checks = {}
        for gap in GAPS:
            cells = {
                (p, y): sum(
                    r["gap_us"] == gap and r["predicted"] == p and r["observed"] == y for r in measurements
                )
                for p, y in product((0, 1), repeat=2)
            }
            checks[str(gap)] = {
                "correct_positive": cells[1, 1],
                "correct_negative": cells[0, 0],
                "false_positive": cells[1, 0],
                "false_negative": cells[0, 1],
                "passed": min(cells[1, 1], cells[0, 0]) > 0 and cells[1, 0] + cells[0, 1] == 0,
            }
        print(checks)
        lab.save(out / "transfer_gates.json", checks)
        lab.save(out / "transfer_manifest.json.gz", {"train": original, "check": metadata})
    else:
        csv_write(weights_file, weights)
        metadata["weights_sha"] = checksum(weights_file)
        lab.save(folder / "training.json", metadata)
        print(metadata["weights_sha"], weights_file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--prediction", type=Path)
    parser.add_argument("--sha")
    args = parser.parse_args()
    lab.BIN = lab.LAB / "target/release/examples/temporal_pairing"
    run(args.folder, args.out, args.prediction, args.sha)
