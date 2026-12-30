"""Check exact restarts of the desktop observer on one archived VGA input, without a guest."""

import argparse
import gzip
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_model.visual_frame import SCREEN_SHA256, stimulus

from . import journal, live, partitions

PROFILES = ("cortical", "hippocampal")
SEED = 32024
STEPS = 20
SPLITS = (7, 8, 13, STEPS)
RESOLUTIONS = (16, 64)
REFERENCE = Path(__file__).with_name("partition-replay.json.gz")
OPTIONS = {
    "native": [],
    **{f"h{n}": ["--hemispheres", str(n)] for n in (1, 2, 3, 4, 6, 8, 16)},
    "h4_layers": ["--hemispheres", "4", "--layers", "4"],
    "h4_clusters": ["--hemispheres", "4", "--clusters", "4"],
    "asymmetric": ["--hemisphere-sizes", "96,64,48,48", "--layers", "4"],
    "fixed_native": ["--fixed-topology"],
    "fixed_h4_clusters": ["--hemispheres", "4", "--clusters", "4", "--fixed-topology"],
}


def configuration(profile, name, resolution):
    args = live.argument_parser().parse_args(
        [
            "unused",
            "unused",
            "--seed",
            str(SEED),
            "--architecture",
            profile,
            "--cells",
            "256",
            "--resolution",
            str(resolution),
            "--coding",
            "poisson",
            "--verify",
            "--keyboard",
            "full",
            "--mode",
            "desktop",
            "--independent-desktop",
            "--split-desktop-motor",
            "--desktop-direction-regulation",
            "--desktop-button-regulation",
            "--visual-exposure",
            *OPTIONS[name],
        ]
    )
    return live.model_settings(args, None)


def history(config, frame, directory, stops):
    previous = None
    sent = []
    first = None
    rows = []
    for end in stops:
        file = directory / f"{end}.nvm"
        with journal.process(config, load_model=previous, save_model=file) as (header, query, _):
            partitions.check_header(config, header)
            if (
                header["window_us"] != 50_000
                or header.get("offset", 0) != len(rows)
                or header.get("structure_at", 0) != len(rows)
            ):
                raise ValueError("observer restarted at another time")
            if previous is None:
                first = header
            else:
                if any(
                    header.get(k) != first.get(k)
                    for k in ("keys", "hemispheres", "framework_revision")
                ):
                    raise ValueError("observer changed the keyboard, partition or framework")
                # The last applied action is the host's responsibility, outside the .nvm.
                saved = json.loads(previous.with_suffix(".json").read_bytes())
                if saved["native"]["sha256"] != journal.fingerprint(previous):
                    raise ValueError("checkpoint differs from its action copy record")
                sent = journal.native_feedback(saved, header)
            while len(rows) < end:
                # Supply the pending model output as the next feedback. No host device is used.
                result = query(journal.observation(frame, sent, None))
                if (
                    result["identical"] is not True
                    or result["start"] != len(rows) * 50_000 + 1
                    or result["end"] != (len(rows) + 1) * 50_000
                ):
                    raise ValueError("invalid clock or twin")
                del result["model_us"]
                sent = live.transmitted("desktop", header["keys"], result, len(rows), 1)
                rows.append(result)
        if end != stops[-1]:
            journal.store(
                file.with_suffix(".json"),
                {
                    "native": {
                        "sha256": journal.fingerprint(file),
                        "offset": len(rows),
                        "last_sent": sent,
                    }
                },
            )
            sent = []
        previous = file
    return first, rows, previous


def replay(config, frame):
    with TemporaryDirectory(prefix="nerva-desktop-replay-") as root:
        base = Path(root)
        straight = base / "straight"
        split = base / "split"
        straight.mkdir()
        split.mkdir()
        header, rows, final = history(config, frame, straight, (STEPS,))
        other, resumed, checkpoint = history(config, frame, split, SPLITS)
        if header != other:
            raise ValueError("different initial observer headers")
        for i, (a, b) in enumerate(zip(rows, resumed, strict=True)):
            if a != b:
                raise ValueError(f"observer output differs at window {i + 1}")
        if final.read_bytes() != checkpoint.read_bytes():
            raise ValueError("different final checkpoint after restarts")
        formed = sum(len(r["growth"]) for r in rows)
        pruned = sum(len(r["pruned"]) for r in rows)
        if config.get("fixed_topology") and (formed or pruned):
            raise ValueError("fixed topology changed")
        if header["initial"]["synapses"] + formed - pruned != rows[-1]["synapses"]:
            raise ValueError("inconsistent growth balance")
        return {
            "configuration": config,
            "framework_revision": header.get("framework_revision"),
            "windows": len(rows),
            "formed": formed,
            "pruned": pruned,
            "outputs": sum(bool(r["keys"]) for r in rows),
            "pending_at_split": [n for n in SPLITS[:-1] if rows[n - 1]["keys"]],
            "copy_arrivals_after_split": [rows[n]["copies"] for n in SPLITS[:-1]],
            "trace_sha256": hashlib.sha256(journal.compact([header, rows]).encode()).hexdigest(),
            "checkpoint_sha256": journal.fingerprint(final),
        }


def compare(jobs=1):
    engine = journal.fingerprint()
    with TemporaryDirectory(prefix="nerva-desktop-frame-") as root:
        frame = Path(root) / "first.ppm"
        frame.write_bytes(stimulus())

        def one(pair):
            resolution, profile, name = pair
            return f"{resolution}_{profile}_{name}", replay(
                configuration(profile, name, resolution), frame
            )

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            measurements = dict(pool.map(one, product(RESOLUTIONS, PROFILES, OPTIONS)))
    if engine != journal.fingerprint():
        raise ValueError("observer changed during the comparison")
    return {
        "observer": engine,
        "screen": SCREEN_SHA256,
        "restarts_after": list(SPLITS[:-1]),
        "verified": measurements,
    }


def check(report, path=REFERENCE):
    with gzip.open(path) as stream:
        expected = json.load(stream)
    if report.keys() != expected.keys() or any(
        report[key] != expected[key] for key in expected if key != "observer"
    ):
        raise ValueError("different inputs, settings, traces or checkpoints")
    return {
        "matched": len(report["verified"]),
        "same_observer_binary": report["observer"] == expected["observer"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=1)
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare all traces and final files with the archived run",
    )
    args = parser.parse_args()
    result = compare(args.jobs)
    print(
        json.dumps(
            check(result) if args.check else result, sort_keys=True, allow_nan=False, indent=2
        )
    )
