"""Offline cross-visit readout for matched intact, sham and rate-corrected checkpoints.

Segment 2 supplies the original 24 calibration pairs. Segment 4 supplies 24 new
test pairs with neither RGB orientation in the history through segment 3.
Only exact frame identities are excluded. Similar scenes and similar 16×16
receptor inputs remain possible. The manipulation exchanges image halves.
Brightness is already encoded by the sensors. The task measures recoverability
of that property, not comprehension, image recognition or goal-directed action.

Primary contrast: corrected versus sham core-pattern accuracy at lag zero,
separately with learning on/off on the common 96-image background. The probes
themselves are frozen. Both members of every pair stay together. The paired
label-swap tail is descriptive for a single developmental history.

With --frozen-background both copies run without weight updates, development
or homeostasis throughout the 96 background frames. Active and off are then
identical duplicates, retained solely as a consistency check. Spiking, queued
events and visual exposure still evolve throughout that observation period.
"""

import argparse
import gzip
import json
import subprocess
from hashlib import sha256
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import ImageChops

from . import journal, partitions, rate_audit
from . import line_information as info
from . import line_inputs as inputs

ARMS = ("intact", "sham", "corrected")
OFFSETS = inputs.OFFSETS[1:]
SIZE = inputs.SIZE
BINARY = Path(__file__).resolve().parents[1] / inputs.BINARY


def frame_hash(frame):
    return sha256(f"{frame.width},{frame.height}:".encode() + frame.tobytes()).hexdigest()


def swapped_hash(frame):
    if frame.mode != "RGB" or frame.width % 16:
        raise ValueError("unmatched RGB receptor columns")
    return frame_hash(ImageChops.offset(frame, frame.width // 2, 0))


def holdout(folder, rows, seen, *, minimum_contrast=12):
    """Filter candidates before stratification. The exact half-swap is an involution."""
    forbidden = set(seen)

    def candidates():
        for row in rows:
            key = row["image"]
            if row["phase"] == 2 or row["i"] % 10 or key in forbidden:
                continue
            delta = inputs.contrast(folder / "frames" / (key + ".png"))
            if abs(delta) < minimum_contrast:
                continue
            frame = rate_audit.frame(folder, key)
            other = swapped_hash(frame)
            if other in forbidden or other == key:
                continue
            forbidden.update((key, other))
            yield row["i"], delta, key

    return inputs.select(candidates(), set(), minimum_contrast=minimum_contrast)


def prepare(root, tmp, binary=BINARY):
    with gzip.open(Path(__file__).with_name("line-results.json.gz")) as stream:
        base = json.load(stream)["information"]["panel"]
    folders = [root / "guarded" / f"segment-{i:04d}" for i in range(1, 5)]
    prior = [root / p for p in ("start", "round1", "long/segment-0001", "carried")]
    seen = set()
    meta = []
    previous = None
    for folder in prior + folders:
        m = journal.validated(folder)
        journal.native_input(folder, m, observer=root / "bin" / "observe")
        if previous is not None and (
            m["parent_hash"] != journal.fingerprint(previous / "meta.json")
            or m["config"] != meta[0]["config"]
        ):
            raise ValueError("different source history")
        previous = folder
        meta.append(m)
        if folder != folders[-1]:
            seen.update(r["image"] for r in journal.entries(folder))
    if (
        base["source"] != meta[0]["journal_sha256"]
        or base["journals"] != [m["journal_sha256"] for m in meta[-4:-1]]
        or base["checkpoints"] != [m["native"]["sha256"] for m in meta[-4:-1]]
        or [m["native"]["offset"] for m in meta[-4:-1]] != list(inputs.OFFSETS)
        or base["offsets"] != list(inputs.OFFSETS)
        or any(m["framework_revision"] != base["framework"] for m in meta)
        or meta[-1].get("new_environment")
        or meta[-1]["rest_phases"] != [2]
    ):
        raise ValueError("unmatched source panel")
    with gzip.open(folders[0] / "header.json.gz") as stream:
        header = json.load(stream)
    partitions.check_header(meta[-4]["config"], header)
    if base["groups"] != [[i - 256 for i in part] for part in header["hemispheres"]["parts"]]:
        raise ValueError("hemisphere mapping changed")
    background = []
    for r in islice(journal.entries(prior[0]), 4 * SIZE):
        frame = tmp / f"background-{r['i']}.ppm"
        journal.restore_frame(prior[0], r["image"], frame)
        background.append(str(frame))
    calibration = inputs.select(
        (
            (r["i"], inputs.contrast(folders[1] / "frames" / (r["image"] + ".png")), r["image"])
            for r in journal.entries(folders[1])
            if r["phase"] != 2 and r["i"] % 10 == 0
        ),
        set(),
    )
    if [[i, round(delta, 5)] for i, delta, _ in calibration] != base["images"][:SIZE]:
        raise ValueError("calibration differs from the original panel")
    for _, _, key in calibration:
        seen.add(swapped_hash(rate_audit.frame(folders[1], key)))
    test = holdout(folders[3], journal.entries(folders[3]), seen)
    images = []
    samples = []
    for folder, selected in ((folders[1], calibration), (folders[3], test)):
        if len(selected) != SIZE or sum(delta > 0 for _, delta, _ in selected) != SIZE // 2:
            raise ValueError("unbalanced image set")
        for i, delta, key in selected:
            frame = tmp / f"cue-{len(images)}.ppm"
            journal.restore_frame(folder, key, frame)
            images.append(str(frame))
            samples.append([i, round(delta, 5)])
    panel = {
        "images": samples,
        "groups": base["groups"],
        "framework": base["framework"],
        "binary": journal.fingerprint(binary),
        "source": base["source"],
        "journals": [m["journal_sha256"] for m in meta[-4:]],
        "calibration_segment": 2,
        "test_segment": 4,
        "novel_rgb_orientations": 2 * SIZE,
    }
    return panel, meta[-4:], background, images


def verify_models(directory, checkpoint, source, offset):
    manifest = json.loads((directory / "summary.json").read_bytes())
    if (
        manifest["offset"] != offset
        or checkpoint["native"]["offset"] != offset
        or manifest["framework"] != checkpoint["framework_revision"]
        or manifest["source"] != source["native"]["sha256"]
        or manifest["journal"] != checkpoint["journal_sha256"]
        or manifest["expected"] != checkpoint["native"]["sha256"]
        or manifest["hashes"]["intact"] != manifest["expected"]
        or manifest["from"] != inputs.OFFSETS[OFFSETS.index(offset)]
    ):
        raise ValueError("unmatched replay endpoint")
    for arm in ARMS:
        if manifest["hashes"][arm] != journal.fingerprint(directory / arm / "model.nvm"):
            raise ValueError("changed replay model")
    return {arm: manifest["hashes"][arm] for arm in ARMS}


def sensory_counts(raw):
    """The native program checks exact external events within each arm.

    Between loaded checkpoints only the logged counts, last input times and
    sensory spike vectors are available. Compare these for every probe window.
    """
    for pair in raw["pairs"]:
        for orientation in pair["responses"]:
            for mode in ("active", "off"):
                for window in orientation[mode]["windows"]:
                    yield tuple(
                        window[k] for k in ("end", "pulses", "arrivals", "last_input_us", "visual")
                    )


def core_readout(raw, panel, mode):
    ordered = []
    for pair, (_, delta) in zip(raw["pairs"], panel["images"], strict=True):
        responses = pair["responses"][:: 1 if delta > 0 else -1]
        ordered.append([r[mode]["windows"][0]["core"] for r in responses])
    vectors = np.array(ordered, dtype=np.int64)
    if vectors.shape != (2 * SIZE, 2, 256):
        raise ValueError("incomplete core responses")
    return vectors[:SIZE], vectors[SIZE:]


def comparison(raws, panel, offset):
    sensory = list(sensory_counts(raws["intact"]))
    summaries = {}
    for arm, raw in raws.items():
        if raw["layout"] != raws["intact"]["layout"] or list(sensory_counts(raw)) != sensory:
            raise ValueError("unmatched sensory observations")
        summaries[arm] = info.block(raw, panel, offset)
    modes = {}
    for mode in ("active", "off"):
        sham_train, _ = core_readout(raws["sham"], panel, mode)
        predictions = {}
        metrics = {}
        for arm in ARMS:
            train, test = core_readout(raws[arm], panel, mode)
            predictions[arm] = info.classify(train, test)
            lag = summaries[arm]["arms"][mode]["lag"]
            cue = lag[0]
            if info.stats(predictions[arm]) != cue["scores"]["core_pattern"]:
                raise ValueError("inconsistent readout")
            metrics[arm] = {
                "cue": {
                    k: cue["scores"][k]
                    for k in (
                        "core_pattern",
                        "core_count",
                        "core_centered",
                        "motor_pattern",
                        "visual_pattern",
                        "h1_pattern",
                        "h2_pattern",
                        "h3_pattern",
                        "h4_pattern",
                    )
                },
                "sham_calibrated_core": info.stats(info.classify(sham_train, test)),
                "paired_rank": cue["paired_rank"]["core_pattern"],
                "changed_motor_pairs": cue["changed_pairs"],
                "silent": cue["silent"],
                "core_by_lag": [r["scores"]["core_pattern"]["correct"] for r in lag],
                "core_spikes_by_lag": [r["spikes"]["core"] for r in lag],
                "cue_spikes": cue["spikes"],
                "first_dark_complete_pairs": lag[1].get("no_residual"),
            }
        modes[mode] = {
            "arms": metrics,
            "corrected_vs_sham": info.paired_gain(predictions["sham"], predictions["corrected"]),
            "intact_vs_sham": info.paired_gain(predictions["sham"], predictions["intact"]),
        }
    off = {arm: summaries[arm]["arms"]["off"]["lag"][0] for arm in ARMS}
    return {
        "offset": offset,
        "residual_pairs": summaries["intact"]["residual_pairs"],
        "active_background_changes": {arm: summaries[arm]["changes"] for arm in ARMS},
        "off_vs_active": {
            arm: {
                "core_pattern": row["paired_vs_active"],
                "active_calibrated_core": row["fixed_readout"]["core_pattern"],
                "changed_motor_proposals": row["changed_from_active"],
            }
            for arm, row in off.items()
        },
        "background": modes,
    }


def check_frozen(result):
    if len(result["pairs"]) != 2 * SIZE:
        raise ValueError("incomplete frozen panel")
    for pair in result["pairs"]:
        if (
            pair["history"] != [0, 0]
            or len(pair["responses"]) != 2
            or any(r["active"] != r["off"] for r in pair["responses"])
        ):
            raise ValueError("unequal or changing frozen copies")


def frozen_probe(folder, checkpoint, images, background, binary):
    native = checkpoint["native"]
    plan = {
        "checkpoint": str(folder / "model.nvm"),
        "offset": native["offset"],
        "feedback": native["last_sent"],
        "blocked": native.get("last_blocked_motion"),
        "background": background,
        "images": images,
        "freeze_background": True,
    }
    result = json.loads(subprocess.check_output([binary], input=journal.compact(plan).encode()))
    if (
        result["framework"] != checkpoint["framework_revision"]
        or journal.fingerprint(folder / "model.nvm") != native["sha256"]
    ):
        raise ValueError("unmatched engine or checkpoint")
    check_frozen(result)
    return result


def run(root, comparison_dir, offsets, *, binary=BINARY, frozen_background=False):
    root, comparison_dir, binary = root.resolve(), comparison_dir.resolve(), binary.resolve()
    if comparison_dir.is_relative_to(root):
        raise ValueError("keep replay results separate from the archive")
    output = comparison_dir / ("information-frozen" if frozen_background else "information")
    probe = frozen_probe if frozen_background else inputs.simulate
    with TemporaryDirectory() as work:
        panel, meta, background, images = prepare(root, Path(work), binary)
        if frozen_background:
            panel["freeze_background"] = True
        output.mkdir(mode=0o700, parents=True, exist_ok=True)
        manifest = output / "panel.json"
        if manifest.exists():
            if json.loads(manifest.read_bytes()) != panel:
                raise ValueError("input panel changed")
        else:
            journal.store(manifest, panel)
        print("held-out panel fixed", journal.fingerprint(manifest), flush=True)
        for offset in offsets:
            checkpoint = meta[1 + OFFSETS.index(offset)]
            directory = comparison_dir / str(offset)
            hashes = verify_models(directory, checkpoint, meta[0], offset)
            raw = {}
            for arm in ARMS:
                if journal.fingerprint(binary) != panel["binary"]:
                    raise ValueError("diagnostic binary changed")
                # Each branch was driven by the same recorded physical history.
                # Preserve the last actual feedback, not the offline proposal.
                native = {**checkpoint["native"], "sha256": hashes[arm]}
                raw[arm] = probe(
                    directory / arm, checkpoint | {"native": native}, images, background, binary
                )
            result = comparison(raw, panel, offset)
            if frozen_background:
                result["freeze_background"] = True
            result.update(models=hashes, panel_sha256=journal.fingerprint(manifest))
            dest = output / f"{offset}.json"
            if dest.exists() and json.loads(dest.read_bytes()) != result:
                raise ValueError("result differs from previous measurement")
            if not dest.exists():
                journal.store(dest, result)
            for mode, row in result["background"].items():
                print(
                    offset,
                    mode,
                    {k: v["cue"]["core_pattern"]["correct"] for k, v in row["arms"].items()},
                    row["corrected_vs_sham"],
                    flush=True,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("comparison_dir", type=Path)
    parser.add_argument("--offset", action="append", type=int, choices=OFFSETS)
    parser.add_argument("--frozen-background", action="store_true")
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    run(
        args.root,
        args.comparison_dir,
        args.offset or OFFSETS,
        binary=args.binary,
        frozen_background=args.frozen_background,
    )
