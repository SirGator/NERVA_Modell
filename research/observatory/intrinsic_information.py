"""Frozen functional probes for the intrinsic plasticity pilot.

The brightness readout uses the original segment-2 calibration and the same
unseen RGB pairs from segment 4 as rate_information. On fresh forks we also
present AA, BA, BB and AB for each original A and exchanged B. The primary
relation readout sees the second 50 ms alone. Both individual positions are
exactly balanced between repetition and change. All four responses belonging
to one image remain together for calibration, testing and sign swaps.

Visual exposure, queued pulses and short-term release remain dynamic. Equal
last frames can produce different sensory activity. Above-chance readout is
not evidence of an abstract repetition rule or independent memory formation.
"""

import argparse
import json
import os
import subprocess
import tarfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from sensory_model.build import RESEARCH, REVISION

from . import journal
from . import line_information as info
from . import rate_information as rate
from .intrinsic_line import (
    FINE,
    RESOLUTION,
    START,
    STEPS,
    SYMMETRIC,
    final_path,
    sealed_input,
)

BIN = RESEARCH / "target/intrinsic-information/release/examples"
WRITER = "2b5264e670ad6496bb074e954208c9d256ff0e41"
SIZE = rate.SIZE
LAYERS = {"visual": 256, "core": 256, "motor": 105}
ARMS = ("A", "B", "C", "D", "E", "F", "G", "H", "Cplain", "Epos", "intact")
CHEMISTRY = ("intact", "C", "E", "F", "Fflat")
CONTRASTS = (
    ("Efine", "E"),
    ("Efine", "C"),
    ("Elag", "Efine"),
    ("Elag", "E"),
    ("Elag", "C"),
    ("Erate", "Efine"),
    ("Erate", "E"),
    ("Erate", "C"),
    ("F", "Fflat"),
    ("Fflat", "E"),
    ("A", "C"),
    ("B", "A"),
    ("D", "C"),
    ("E", "C"),
    ("F", "C"),
    ("E", "D"),
    ("F", "E"),
    ("G", "F"),
    ("H", "C"),
    ("G", "H"),
    ("C", "Cplain"),
    ("Epos", "E"),
    ("Esym", "E"),
    ("Esym", "C"),
)


def build():
    """Keep both observations on the recorded framework and in an isolated target."""
    out = BIN.parents[1]
    out.mkdir(parents=True, exist_ok=True)
    archive = subprocess.check_output(
        ["git", "-C", RESEARCH.parents[1] / "NERVA", "archive", REVISION, "Cargo.toml", "src"]
    )
    with TemporaryDirectory(dir=out, prefix="framework-") as src:
        with tarfile.open(fileobj=BytesIO(archive)) as files:
            files.extractall(src, filter="data")
        for action in ("build", "test"):
            subprocess.run(
                [
                    "cargo",
                    "--config",
                    "paths=" + json.dumps([src]),
                    action,
                    "--locked",
                    "--release",
                    "--offline",
                    "--example",
                    "intrinsic_order",
                    "--example",
                    "line_information",
                    "--target-dir",
                    out,
                ],
                cwd=RESEARCH,
                env=os.environ | {"NERVA_OBSERVER_FRAMEWORK": REVISION},
                check=True,
            )


def relation_vectors(pairs, layer, lag):
    """Axes: original image, last orientation, repeated/changed, neuron."""
    data = np.asarray(
        [
            [
                [pair[first]["successors"][last][lag][layer] for first in (last, 1 - last)]
                for last in (0, 1)
            ]
            for pair in pairs
        ],
        dtype=np.int64,
    )
    if data.shape != (2 * SIZE, 2, 2, LAYERS[layer]) or np.any(data < 0):
        raise ValueError("incomplete or negative spike counts")
    return data


def repeated_scores(data):
    """A fixed integer nearest-centroid rule, with ties classified as change."""
    train, test = (x.reshape(2 * SIZE, 2, -1) for x in np.split(data, 2))
    pred = np.asarray(info.classify(train, test)).reshape(SIZE, 2, 2)
    # One swap per image. Keep the two matched ending orientations together.
    by_image = pred.sum(axis=1).tolist()
    gain = info.paired_gain([[0, 0]] * SIZE, by_image)
    repeat, change = pred.sum(axis=(0, 1)).tolist()
    return {
        "correct": 2 * SIZE + gain["delta"],
        "repetitions_correct": repeat,
        "changes_correct": 2 * SIZE - change,
        "swap_tail": gain["swap_tail"],
        "test_spikes": int(test.sum()),
    }, by_image


def check_order(order, single, offset):
    """Match the first window exactly against the independent single-image run."""
    if (
        order["framework"] != single["framework"]
        or len(order["background"]) != 4 * SIZE
        or len(order["pairs"]) != 2 * SIZE
    ):
        raise ValueError("wrong framework or stimulus count")
    signature = sha256(journal.compact(order["background"]).encode())
    for i, (row, pair) in enumerate(zip(single["pairs"], order["pairs"], strict=True)):
        if len(pair) != 2:
            raise ValueError("missing first orientation")
        for side, probe in enumerate(pair):
            first = probe["first"]
            original = row["responses"][side]["active"]["windows"][0]
            if any(
                first[k] != original[k]
                for k in ("end", "pulses", "arrivals", "last_input_us", *LAYERS)
            ):
                raise ValueError("first window differs from brightness probe")
            signal = [first[k] for k in ("input_hash", "pulses", "arrivals", "visual")]
            signature.update(journal.compact(signal).encode() + b"\n")
            if len(probe["successors"]) != 2:
                raise ValueError("missing second orientation")
            for trace in probe["successors"]:
                if len(trace) != 3:
                    raise ValueError("missing response window")
                for lag, x in enumerate(trace):
                    if x["end"] != (offset + 2 * i + 4 + lag) * 50_000 or (
                        lag == 2 and (x["arrivals"] or x["pulses"])
                    ):
                        raise ValueError("mismatched probe time or late input")
                    signal = [x[k] for k in ("input_hash", "pulses", "arrivals", "visual")]
                    signature.update(journal.compact(signal).encode() + b"\n")
    return signature.hexdigest()


def relation_summary(order):
    rows = []
    core_predictions = None
    for lag in range(3):
        sequences = [
            [pair[first]["successors"][last][lag] for first in (last, 1 - last)]
            for pair in order["pairs"][SIZE:]
            for last in (0, 1)
        ]
        row = {
            "different_input_trains": sum(x["input_hash"] != y["input_hash"] for x, y in sequences),
            "different_receptor_counts": sum(x["visual"] != y["visual"] for x, y in sequences),
            "responses_with_input": sum(x["arrivals"] > 0 for pair in sequences for x in pair),
        }
        for name in LAYERS:
            vectors = relation_vectors(order["pairs"], name, lag)
            row[name], predictions = repeated_scores(vectors)
            if name == "core":
                counts = vectors.sum(axis=-1, keepdims=True)
                row["core_count"], _ = repeated_scores(counts)
                row["core_centered"], _ = repeated_scores(vectors * vectors.shape[-1] - counts)
                del row["core_centered"]["test_spikes"]
                if not lag:
                    core_predictions = predictions
        rows.append(row)
    return rows, core_predictions


def single_summary(single, panel, offset):
    outcome = info.block(single, panel, offset)
    rows = outcome["arms"]["active"]["lag"]
    train, test = rate.core_readout(single, panel, "active")
    predictions = info.classify(train, test)
    if info.stats(predictions) != rows[0]["scores"]["core_pattern"]:
        raise ValueError("inconsistent brightness calibration")
    return {
        "scores": rows[0]["scores"],
        "spikes": rows[0]["spikes"],
        "core_by_lag": [row["scores"]["core_pattern"]["correct"] for row in rows],
        "residual_pairs": outcome["residual_pairs"],
        "changed_motor_pairs": rows[0]["changed_pairs"],
        "silent": rows[0]["silent"],
    }, predictions


def check_native(order, arm, panel):
    policy = {
        "pair": arm in ("intact", "A", "B"),
        "rate_us": 2_000_000 if arm == "B" else None,
        "development": arm in ("intact", "G", "H"),
        "visual_release": 0 if arm in ("intact", "Cplain") else 1024,
    }
    groups = order["groups"]
    if (
        order["source_policy"] != policy
        or order["seed"] != panel["seed"]
        or len(groups) != 4
        or sorted(i for group in groups for i in group) != list(range(256))
        or ("groups" in panel and groups != panel["groups"])
    ):
        raise ValueError(f"{arm} source policy or hemisphere membership differs")


def observe(folder, checkpoint, images, background, panel):
    native = checkpoint["native"]
    single = rate.frozen_probe(folder, checkpoint, images, background, BIN / "line_information")
    plan = {
        "checkpoint": str(folder / "model.nvm"),
        "offset": native["offset"],
        "feedback": native["last_sent"],
        "blocked": native.get("last_blocked_motion"),
        "background": background,
        "images": images,
    }
    order = json.loads(
        subprocess.check_output([BIN / "intrinsic_order"], input=journal.compact(plan).encode())
    )
    if journal.fingerprint(folder / "model.nvm") != native["sha256"]:
        raise ValueError("model changed during observation")
    check_native(order, folder.name, panel)
    signature = check_order(order, single, native["offset"])
    bright, b = single_summary(single, panel | {"groups": order["groups"]}, native["offset"])
    sequence, s = relation_summary(order)
    result = {"brightness": bright, "sequence": sequence, "source_policy": order["source_policy"]}
    return result, {"brightness": b, "sequence": s}, signature, order["groups"]


def verify_models(directory, source, child, offset):
    manifest = json.loads((directory / "summary.json").read_bytes())
    hashes = manifest["hashes"]
    if (
        manifest["offset"] != offset
        or manifest["framework"] != WRITER
        or manifest["recorded_framework"] != child["framework_revision"]
        or child["framework_revision"] != REVISION
        or manifest["journal"] != child["journal_sha256"]
        or (
            set(hashes) != set(ARMS)
            and (
                offset != 1000
                or set(hashes) not in (set(SYMMETRIC), set(CHEMISTRY), set(RESOLUTION))
            )
        )
    ):
        raise ValueError("unmatched pilot summary")
    if offset in (14853, 38853, 74853):
        if (
            manifest["source"] != source["native"]["sha256"]
            or manifest["from"] != source["native"]["offset"]
            or manifest["seed"] is not None
            or manifest["expected"] != child["native"]["sha256"]
            or child["native"]["offset"] != offset
            or hashes["intact"] != child["native"]["sha256"]
        ):
            raise ValueError("wrong full trajectory or archive control")
    elif (
        offset != 1000
        or manifest["from"] != 0
        or manifest["source"] is not None
        or manifest["expected"] is not None
        or type(manifest["seed"]) is not int
    ):
        raise ValueError("unrecognized fresh trajectory")
    for arm, expected in hashes.items():
        if journal.fingerprint(directory / arm / "model.nvm") != expected:
            raise ValueError("model differs from pilot summary")
    return manifest


def pending(folder, child, offset):
    if offset == child["native"]["offset"]:
        return child["native"]
    # A fresh seed starts its own clock at zero on the same recorded inputs.
    row = next(islice(journal.entries(folder), offset - 1, offset))
    if row["i"] != offset - 1:
        raise ValueError("missing final physical feedback")
    return {
        "offset": offset,
        "last_sent": row["sent"],
        "last_blocked_motion": row.get("blocked_motion"),
    }


def aggregate(outcomes):
    if len({signature for _, _, signature in outcomes.values()}) != 1:
        raise ValueError("different sensory input or visual activity across arms")
    gains = {}
    for arm, control in CONTRASTS:
        if arm in outcomes and control in outcomes:
            gains[f"{arm}_vs_{control}"] = {
                task: info.paired_gain(outcomes[control][1][task], outcomes[arm][1][task])
                for task in ("brightness", "sequence")
            }
    return {
        "arms": {arm: x[0] for arm, x in outcomes.items()},
        "gains": gains,
        "input_signature": next(iter(outcomes.values()))[2],
    }


def save(path, result):
    if path.exists():
        if json.loads(path.read_bytes()) != result:
            raise ValueError("output differs from previous measurement")
    else:
        journal.store(path, result)


def run(root, pilot, offset=14853, workers=2, last_segment=None):
    root, pilot = root.resolve(), pilot.resolve()
    if pilot.is_relative_to(root):
        raise ValueError("keep pilot data outside the archive")
    last_segment = final_path(last_segment, offset, pilot)
    directory = pilot / str(offset)
    output = pilot / "information"
    with TemporaryDirectory() as work:
        panel, meta, history, images = rate.prepare(root, Path(work), BIN / "line_information")
        source, child = meta[:2]
        folder = root / "guarded/segment-0002"
        if offset in (38853, 74853):
            stage = (offset - START) // STEPS
            prev = root / "guarded" / f"segment-{stage:04d}"
            source = journal.validated(prev)
            journal.native_input(prev, source, observer=root / "bin/observe")
            folder, child = sealed_input(root, stage + 1, prev, source, last_segment)
            if child["config"] != meta[1]["config"] or json.loads(
                (directory / "summary.json").read_bytes()
            )["parent_summary"] != journal.fingerprint(
                pilot / str(offset - STEPS) / "summary.json"
            ):
                raise ValueError("unmatched later trajectory")
        manifest = verify_models(directory, source, child, offset)
        override = pending(folder, child, offset)
        output.mkdir(mode=0o700, exist_ok=True)
        panel.update(
            order_binary=journal.fingerprint(BIN / "intrinsic_order"),
            freeze_background=True,
            writer=WRITER,
            train_pairs=SIZE,
            test_pairs=SIZE,
            seed=manifest.get("seed") if offset == 1000 else meta[1]["config"]["seed"],
        )
        if offset == 1000:
            # The original seed's shuffled hemisphere membership cannot be reused.
            del panel["groups"]

        def one(arm):
            native = override | {"sha256": manifest["hashes"][arm]}
            return observe(directory / arm, child | {"native": native}, images, history, panel)

        arms = [
            arm for arm in (*ARMS, "Esym", "Fflat", "Cfine", *FINE) if arm in manifest["hashes"]
        ]
        with ThreadPoolExecutor(max_workers=workers) as pool:
            outcomes = dict(zip(arms, pool.map(one, arms), strict=True))
        panel["groups"] = outcomes[arms[0]][3]
        if any(outcome[3] != panel["groups"] for outcome in outcomes.values()):
            raise ValueError("different hemispheres within a seed")
        result = aggregate({arm: outcome[:3] for arm, outcome in outcomes.items()})
        if (
            panel["binary"] != journal.fingerprint(BIN / "line_information")
            or panel["order_binary"] != journal.fingerprint(BIN / "intrinsic_order")
            or manifest != verify_models(directory, source, child, offset)
        ):
            raise ValueError("pilot inputs changed")
        save(output / "panel.json", panel)
        result.update(
            offset=offset,
            seed=panel["seed"],
            models=manifest["hashes"],
            panel_sha256=journal.fingerprint(output / "panel.json"),
            summary_sha256=journal.fingerprint(directory / "summary.json"),
        )
        if offset >= 38853:
            # From segment 4 on the archived originals have already been presented.
            result["repeat_panel"] = True
        save(output / f"{offset}.json", result)
        for arm, row in result["arms"].items():
            print(
                offset,
                arm,
                row["brightness"]["scores"]["core_pattern"]["correct"],
                row["sequence"][0]["core"]["correct"],
                flush=True,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("pilot", type=Path)
    parser.add_argument("--offset", type=int, choices=(1000, 14853, 38853, 74853), default=14853)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=2)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--last-segment", type=Path, help="published continuation of segment 6")
    args = parser.parse_args()
    if args.build:
        build()
    run(args.root, args.pilot, args.offset, args.workers, args.last_segment)
