"""Reproduce the original repetition task and equalize the second sensory input."""

import argparse
import gzip
import json
import os
import subprocess
import tarfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import intrinsic_information as pilot
from . import journal
from . import line_information as info
from . import rate_information as rate
from .intrinsic_line import HOUR, START, STEPS, WIDTH, final_path, sealed_input

OUT = pilot.RESEARCH / "target/intrinsic-clamped"
BIN = OUT / "release/examples/intrinsic_clamped"
MODES = ("original", "gap", "clamped")
SIZE = pilot.SIZE
OFFSET = 14853
LATER = 38853


def build():
    OUT.mkdir(exist_ok=True, parents=True)
    archive = subprocess.check_output(
        [
            "git",
            "-C",
            pilot.RESEARCH.parents[1] / "NERVA",
            "archive",
            pilot.REVISION,
            "Cargo.toml",
            "src",
        ]
    )
    with TemporaryDirectory(dir=OUT, prefix="framework-") as src:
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
                    "intrinsic_clamped",
                    "--target-dir",
                    OUT,
                ],
                cwd=pilot.RESEARCH,
                env=os.environ | {"NERVA_OBSERVER_FRAMEWORK": pilot.REVISION},
                check=True,
            )


def load(path):
    return json.loads(path.read_bytes())


def paths(offset):
    if offset == OFFSET:
        return OUT / "raw", OUT / "exposure.json.gz"
    if offset == LATER:
        return OUT / "raw-30", OUT / "exposure-30.json.gz"
    if offset == HOUR:
        return OUT / "raw-60", OUT / "exposure-60.json.gz"
    raise ValueError("unrecognized developmental time")


def checkpoints(root, meta, offset, last_segment):
    """Take the pending feedback from the actual endpoint of this replay."""
    if offset == HOUR:
        folder = root / "guarded/segment-0004"
        child = meta[3]
        for number in (5, 6, 7):
            parent = child
            folder, child = sealed_input(root, number, folder, parent, last_segment)
        return parent, child
    return meta[2:4] if offset == LATER else meta[:2]


def collect(root, workers, offset=OFFSET, last_segment=None):
    started = datetime.now(UTC).isoformat()
    before = time.monotonic()
    root = root.resolve()
    last_segment = final_path(last_segment, offset, OUT)
    source = pilot.RESEARCH / "target/intrinsic-pilot"
    archive = source / "information"
    models = source / str(offset)
    panel = load(archive / "panel.json")
    ref_path = archive / f"{offset}.json"
    reference = load(ref_path)
    result, _ = paths(offset)
    result.mkdir(mode=0o700, exist_ok=True)
    with TemporaryDirectory(dir=OUT) as work:
        samples, meta, history, images = rate.prepare(root, Path(work), BIN)
        parent, child = checkpoints(root, meta, offset, last_segment)
        manifest = pilot.verify_models(models, parent, child, offset)
        if offset in (LATER, HOUR) and (
            manifest["parent_summary"]
            != journal.fingerprint(source / str(offset - STEPS) / "summary.json")
            or reference.get("repeat_panel") is not True
        ):
            raise ValueError("wrong parent or image exposure for the repeated panel")
        if offset == HOUR:
            with gzip.open(Path(__file__).with_name("intrinsic-exposure-30.json.gz")) as stream:
                previous = json.load(stream)["source"]
            if (
                previous["binary"] != samples["binary"]
                or previous["panel_sha256"] != reference["panel_sha256"]
            ):
                raise ValueError("changed camera probe or panel since 30 minutes")
        if (
            reference["offset"] != offset
            or any(panel[k] != v for k, v in samples.items() if k != "binary")
            or reference["models"] != manifest["hashes"]
            or reference["panel_sha256"] != journal.fingerprint(archive / "panel.json")
            or reference["summary_sha256"] != journal.fingerprint(models / "summary.json")
        ):
            raise ValueError("the archived comparison differs")
        native = child["native"]
        common = {
            "offset": offset,
            "feedback": native["last_sent"],
            "blocked": native.get("last_blocked_motion"),
            "background": history,
            "images": images,
        }

        def one(arm):
            model = models / arm / "model.nvm"
            request = common | {"checkpoint": str(model)}
            data = json.loads(
                subprocess.check_output([BIN], input=journal.compact(request).encode())
            )
            if (
                data["framework"] != pilot.REVISION
                or samples["binary"] != journal.fingerprint(BIN)
                or journal.fingerprint(model) != reference["models"][arm]
            ):
                raise ValueError("model or binary changed during observation")
            path = result / f"{arm}.json.gz"
            journal.store(path, data)
            print(arm, "finished", flush=True)
            return journal.fingerprint(path)

        with ThreadPoolExecutor(max_workers=workers) as pool:
            outputs = dict(zip(pilot.ARMS, pool.map(one, pilot.ARMS), strict=True))
        timing = {
            "started_utc": started,
            "finished_utc": datetime.now(UTC).isoformat(),
            "collection_seconds": round(time.monotonic() - before, 3),
            "workers": workers,
        }
        journal.store(
            result / "manifest.json",
            {
                "reference_sha256": journal.fingerprint(ref_path),
                "panel_sha256": reference["panel_sha256"],
                "binary": samples["binary"],
                "outputs": outputs,
                "timing": timing,
            },
        )


def check(pairs, mode, offset=OFFSET):
    """Audit the clocks and the three independent input comparisons per last frame."""
    if len(pairs) != 2 * SIZE:
        raise ValueError("unbalanced image panel")
    for i, pair in enumerate(pairs):
        if len(pair[mode]) != 3:
            raise ValueError("missing common ending")
        for item in pair[mode]:
            if len(item["rows"]) != 2 or len(item["different"]) != 3:
                raise ValueError("incomplete matched inputs")
            if mode == "clamped" and any(item["different"]):
                raise ValueError("unmatched external input")
            start = (offset + 2 * i + 3) * 50_000 + 1 + (mode != "original")
            for row in item["rows"]:
                if row["start"] != start or row["end"] != start + 49_999:
                    raise ValueError("wrong second window")
    differences = np.array([[item["different"] for item in p[mode]] for p in pairs])
    return {
        "all_different": differences.sum(axis=(0, 1)).tolist(),
        "test_different": differences[SIZE:].sum(axis=(0, 1)).tolist(),
    }


def vectors(pairs, mode, layer):
    x = np.array(
        [[[row[layer] for row in end["rows"]] for end in pair[mode]] for pair in pairs],
        dtype=np.int64,
    )
    shape = (3, 256) if layer == "bins" else (pilot.LAYERS[layer],)
    if x.shape != (2 * SIZE, 3, 2, *shape) or np.any(x < 0):
        raise ValueError("unmatched neural coordinates")
    return x


def ordered(x, signs):
    # Original ending: AA vs BA. Exchanged ending: BB vs AB.
    repetition = np.stack((x[:, 0], x[:, 1, ::-1]), axis=1)
    # Uniform gray ending: read out the brighter half of the *first* frame.
    gray = x[:, 2].copy()
    gray[~signs] = gray[~signs, ::-1]
    return repetition, gray


def prior_score(features):
    labels = info.classify(features[:SIZE], features[SIZE:])
    stats = info.stats(labels)
    result = {k: stats[k] for k in ("correct", "counts", "swap_tail")}
    test = features[SIZE:]
    result["different_pairs"] = int((test[:, 0] != test[:, 1]).any(axis=1).sum())
    return result, labels


def evaluate(raw, panel, reference, offset=OFFSET, *, all_modes=False):
    pairs = raw["pairs"]
    signs = np.array([delta > 0 for _, delta in panel["images"]])
    results = {}
    predictions = {}
    for mode in MODES:
        result = check(pairs, mode, offset)
        sequence = {}
        previous = {}
        features = {k: vectors(pairs, mode, k) for k in (*pilot.LAYERS, "bins")}
        if not np.array_equal(features["core"], features["bins"].sum(axis=-2)):
            raise ValueError("inconsistent time bins")
        result["test_receptor_differences"] = (
            (features["visual"][SIZE:, :, 0] != features["visual"][SIZE:, :, 1])
            .any(axis=-1)
            .sum(axis=0)
            .tolist()
        )
        for layer in pilot.LAYERS:
            data, gray = ordered(features[layer], signs)
            sequence[layer], votes = pilot.repeated_scores(data)
            previous[layer], earlier = prior_score(gray)
            if layer == "core":
                predictions[mode] = {"repetition": votes, "previous": earlier}
                total = data.sum(axis=-1, keepdims=True)
                sequence["core_count"], _ = pilot.repeated_scores(total)
                sequence["core_centered"], _ = pilot.repeated_scores(data * 256 - total)
                del sequence["core_centered"]["test_spikes"]
                previous["core_count"], _ = prior_score(gray.sum(axis=-1, keepdims=True))
        sequence_bins = []
        prior_bins = []
        for j in range(3):
            data, gray = ordered(features["bins"][..., j, :], signs)
            sequence_bins.append(pilot.repeated_scores(data)[0])
            prior_bins.append(prior_score(gray)[0])
        if mode == "original" and any(reference[k] != v for k, v in sequence.items()):
            raise ValueError("the original sequence readout was not reproduced")
        results[mode] = result | {
            "repetition": sequence,
            "previous": previous,
            "repetition_bins": sequence_bins,
            "previous_bins": prior_bins,
        }
    results["clamped_vs_gap"] = {
        key: info.paired_gain(predictions["gap"][key], predictions["clamped"][key])
        for key in ("repetition", "previous")
    }
    return results, predictions if all_modes else predictions["clamped"]


def later_controls(predictions):
    """Keep the original image as the unit for each change of arm contrast."""
    contrasts = {}
    for arm, control in (("H", "C"), ("G", "H"), ("G", "C")):
        rows = {}
        differences = {}
        for mode in MODES:
            left = predictions[arm][mode]["repetition"]
            right = predictions[control][mode]["repetition"]
            rows[mode] = info.paired_gain(right, left)
            differences[mode] = (np.array(left) - np.array(right)).tolist()
        rows["clamped_vs_gap"] = info.paired_gain(differences["gap"], differences["clamped"])
        contrasts[f"{arm}_vs_{control}"] = rows
    return contrasts


def repeat_metadata(offset, predictions):
    if offset == OFFSET:
        return {}
    return {
        "repeat_panel": True,
        "additional_model_seconds": (offset - START) * WIDTH // 1_000_000,
        "later_controls": later_controls(predictions),
    }


def analyze(offset=OFFSET):
    raw, destination = paths(offset)
    manifest = load(raw / "manifest.json")
    archive = pilot.RESEARCH / "target/intrinsic-pilot/information"
    if (
        manifest["reference_sha256"] != journal.fingerprint(archive / f"{offset}.json")
        or manifest["panel_sha256"] != journal.fingerprint(archive / "panel.json")
        or manifest["binary"] != journal.fingerprint(BIN)
    ):
        raise ValueError("changed reference or diagnostic build")
    reference = load(archive / f"{offset}.json")
    panel = load(archive / "panel.json")
    results = {}
    predictions = {}
    for arm in pilot.ARMS:
        path = raw / f"{arm}.json.gz"
        if journal.fingerprint(path) != manifest["outputs"][arm]:
            raise ValueError("changed diagnostic output")
        with gzip.open(path) as stream:
            data = json.load(stream)
        results[arm], predictions[arm] = evaluate(
            data, panel, reference["arms"][arm]["sequence"][0], offset, all_modes=True
        )
        print(
            arm,
            [
                (
                    results[arm][m]["repetition"]["core"]["correct"],
                    results[arm][m]["previous"]["core"]["correct"],
                )
                for m in MODES
            ],
        )
    gains = {
        f"{arm}_vs_{control}": {
            key: info.paired_gain(
                predictions[control]["clamped"][key], predictions[arm]["clamped"][key]
            )
            for key in ("repetition", "previous")
        }
        for arm, control in pilot.CONTRASTS
        if arm in predictions and control in predictions
    }
    journal.store(
        destination,
        {
            "offset": offset,
            **repeat_metadata(offset, predictions),
            "framework": pilot.REVISION,
            "models": reference["models"],
            "source": manifest,
            "bin_edges_us": [0, 5000, 20000, 50000],
            "difference_order": ["rate_bits", "emissions", "arrivals"],
            "arms": results,
            "clamped_gains": gains,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    parser.add_argument("--offset", type=int, choices=(OFFSET, LATER, HOUR), default=OFFSET)
    parser.add_argument("--last-segment", type=Path, help="published continuation of segment 6")
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.build:
        build()
    collect(args.root, args.workers, args.offset, args.last_segment)
    analyze(args.offset)
