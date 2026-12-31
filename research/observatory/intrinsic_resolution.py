"""Sample local centered learning every 5 ms, leaving the camera and motor clock at 50 ms."""

import argparse
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import intrinsic_evidence as pilot
from . import intrinsic_exposure as exposure
from . import intrinsic_information as info
from . import intrinsic_line as replay
from . import journal
from . import line_information as scores
from . import rate_information as rate
from .line_evidence import check
from .line_history import read

RESULT = Path(__file__).with_name("intrinsic-resolution.json.gz")
BINARY = Path("target/intrinsic-resolution/release/examples/intrinsic_line")
ARMS = replay.RESOLUTION


def train(root, dest, seed):
    root, dest = root.resolve(), dest.resolve()
    check(seed in pilot.SEEDS and not dest.is_relative_to(root), "need a fresh external copy")
    parent = root / "guarded/segment-0001"
    before = journal.validated(parent)
    source = journal.native_input(parent, before, observer=root / "bin/observe")
    folder, meta = replay.sealed_input(root, 2, parent, before)
    path = dest / str(seed)
    path.mkdir(mode=0o700, parents=True, exist_ok=False)
    with TemporaryDirectory(dir=path) as staging:
        stage = Path(staging)
        replay.execute(
            source, folder, before, meta, stage, BINARY.resolve(), seed, replay.BLOCK, False, ARMS
        )
        stage.rename(path / str(replay.BLOCK))


def observe(root, dest, seed):
    path = dest / str(seed)
    info.run(root, path, offset=replay.BLOCK, workers=3)
    return pilot.capture(path, replay.BLOCK, ARMS)


def equalize(root, dest, workers=4):
    """Match actual emitted pulses and arrivals, even with equal image pixels."""
    started = time.monotonic()
    root, dest = root.resolve(), dest.resolve()
    data = {}
    seeds = pilot.SEEDS
    for seed in seeds:
        data[str(seed)] = pilot.capture(dest / str(seed), replay.BLOCK, ARMS)
    with TemporaryDirectory() as work:
        panel, meta, history, images = rate.prepare(root, Path(work), exposure.BIN)
        pending = info.pending(root / "guarded/segment-0002", meta[1], replay.BLOCK)
        for stage in data.values():
            check(
                all(
                    stage["panel"][k] == v
                    for k, v in panel.items()
                    if k not in ("groups", "binary")
                ),
                "camera panel changed",
            )

        def one(job):
            seed, arm = job
            stage = data[str(seed)]
            checkpoint = dest / str(seed) / str(replay.BLOCK) / arm / "model.nvm"
            request = {
                "offset": replay.BLOCK,
                "checkpoint": str(checkpoint),
                "feedback": pending["last_sent"],
                "blocked": pending.get("last_blocked_motion"),
                "background": history,
                "images": images,
            }
            raw = json.loads(
                subprocess.check_output([exposure.BIN], input=journal.compact(request).encode())
            )
            check(
                raw["framework"] == info.REVISION
                and journal.fingerprint(checkpoint) == stage["summary"]["hashes"][arm],
                "wrong framework or modified source",
            )
            reference = stage["probe"]["arms"][arm]["sequence"][0]
            measurements, predictions = exposure.evaluate(
                raw, panel, reference, replay.BLOCK, all_modes=True
            )
            print(
                seed,
                arm,
                "clamped",
                measurements["clamped"]["repetition"]["core"]["correct"],
                flush=True,
            )
            return {
                "responses": measurements,
                "votes": predictions,
                "raw_sha256": pilot.fingerprint(raw),
            }

        jobs = [(seed, arm) for seed in seeds for arm in ARMS]
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for (seed, arm), row in zip(jobs, pool.map(one, jobs), strict=True):
                data[str(seed)].setdefault("camera", {})[arm] = row
        check(journal.fingerprint(exposure.BIN) == panel["binary"], "changed diagnostic binary")
        return {
            "stages": data,
            "camera_binary": panel["binary"],
            "camera_wall_seconds": time.monotonic() - started,
            "workers": workers,
        }


def verify(data):
    archive = read(pilot.ARCHIVE)
    check(
        set(data["stages"]) == {str(seed) for seed in pilot.SEEDS}
        and data["camera_wall_seconds"] > 0
        and len(data["camera_binary"]) == 64,
        "missing stages or camera provenance",
    )
    for seed, stage in data["stages"].items():
        prior = archive[seed]
        base = prior["drift"]["summary"]
        summary, probe = stage["summary"], stage["probe"]
        pilot.verify_stage(
            summary,
            int(seed),
            {"journal": base["journal"], "framework": base["recorded_framework"]},
            ARMS,
        )
        pilot.verify_probe(stage, ARMS, int(seed), prior["first"]["panel"]["images"])
        check(
            stage["panel"] == prior["first"]["panel"]
            and probe["input_signature"] == prior["first"]["probe"]["input_signature"]
            and set(stage["camera"]) == set(ARMS),
            "different image, receptor state or camera inventory",
        )
        arms = summary["blocks"][0]["arms"]
        for arm in ("intact", "A", "C", "E"):
            check(
                all(summary[k][arm] == base[k][arm] for k in ("hashes", "branches", "initial"))
                and arms[arm] == base["blocks"][0]["arms"][arm]
                and probe["arms"][arm] == prior["first"]["probe"]["arms"][arm],
                f"{seed} {arm}: historical control differs",
            )
        check(
            summary["hashes"]["C"] == summary["hashes"]["Cfine"]
            and summary["initial"]["C"] == summary["initial"]["Cfine"]
            and arms["C"] == arms["Cfine"]
            and probe["arms"]["C"] == probe["arms"]["Cfine"]
            and stage["camera"]["C"] == stage["camera"]["Cfine"],
            f"{seed}: sampling alone changed the model",
        )
        for arm in ARMS:
            row = stage["camera"][arm]
            check(len(row["raw_sha256"]) == 64, "missing response provenance")
            for mode in exposure.MODES:
                response = row["responses"][mode]
                check(
                    response["all_different"] == ([0] * 3 if mode == "clamped" else [144] * 3),
                    "unmatched camera input",
                )
                votes = row["votes"][mode]
                for task in ("repetition", "previous"):
                    trial = votes[task]
                    allowed = (0, 1, 2) if task == "repetition" else (0, 1)
                    check(
                        len(trial) == exposure.SIZE
                        and all(
                            len(pair) == 2 and all(v in allowed for v in pair) for pair in trial
                        ),
                        "invalid paired decisions",
                    )
                rep = [sum(pair) for pair in zip(*votes["repetition"], strict=True)]
                check(
                    response["repetition"]["core"]["correct"] == 2 * exposure.SIZE + rep[0] - rep[1]
                    and response["previous"]["core"]["correct"]
                    == scores.stats(votes["previous"])["correct"],
                    "incorrect paired count",
                )
            check(
                all(
                    row["responses"]["original"]["repetition"][k]
                    == probe["arms"][arm]["sequence"][0][k]
                    for k in row["responses"]["original"]["repetition"]
                ),
                "unmatched original sequence readout",
            )
        for arm in replay.FINE:
            row = arms[arm]
            expected = row["structure"]["weights"][0] - summary["initial"][arm]["weights"][0]
            check(
                row["movement"] > 0
                and row["gate"] == replay.BLOCK
                and row["abs_e"] > 0
                and abs(expected - sum(row[k] for k in pilot.DELTA)) < 1e-8
                and abs(row["visual_roundoff"]) < 0.003,
                "unexpected centered learning",
            )


def report(data):
    print("seed arm: weight movement, visual weight change, core/50ms, brightness/48, sequence/96")
    for seed, stage in data["stages"].items():
        stats = stage["summary"]["blocks"][0]["arms"]
        initial = stage["summary"]["initial"]
        for arm in ARMS:
            row = stats[arm]
            brightness = stage["probe"]["arms"][arm]["brightness"]["scores"]["core_pattern"]
            camera = stage["camera"][arm]["responses"]
            print(
                seed,
                arm,
                round(row["movement"], 4),
                round(row["structure"]["weights"][0] - initial[arm]["weights"][0], 4),
                round(row["core"] / replay.BLOCK, 1),
                brightness["correct"],
                [camera[m]["repetition"]["core"]["correct"] for m in exposure.MODES],
                camera["clamped"]["previous"]["core"]["correct"],
            )
        for arm, control in info.CONTRASTS:
            if arm not in replay.FINE or control not in ARMS:
                continue
            votes = [stage["camera"][a]["votes"] for a in (control, arm)]
            gain = scores.paired_gain(*(v["clamped"]["repetition"] for v in votes))
            print(seed, f"{arm} vs {control}", gain)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "NEW_RUN"))
    action.add_argument("--measure", nargs=2, type=Path, metavar=("ROOT", "COMPLETED_RUN"))
    parser.add_argument("--archive", type=Path, default=RESULT)
    args = parser.parse_args()
    if args.collect:
        root, dest = args.collect
        for seed in pilot.SEEDS:
            train(root, dest, seed)
            observe(root, dest, seed)
    if inputs := args.collect or args.measure:
        data = equalize(*inputs)
        verify(data)
        if args.archive.exists():
            parser.error("choose a new archive path for new timed measurements")
        journal.store(args.archive, data)
    else:
        data = read(args.archive)
        verify(data)
    report(data)
