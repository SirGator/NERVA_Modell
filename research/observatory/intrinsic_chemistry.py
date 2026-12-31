"""Isolate the activity dependence of F from a constant gain of 0.65."""

import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from . import intrinsic_evidence as pilot
from . import intrinsic_information as info
from . import intrinsic_line as replay
from . import journal
from .line_evidence import check
from .line_history import read

RESULT = Path(__file__).with_name("intrinsic-chemistry.json.gz")
BINARY = Path("target/intrinsic-alignment/release/examples/intrinsic_line")
ARMS = info.CHEMISTRY


def collect(root, dest):
    root, dest = root.resolve(), dest.resolve()
    if dest.is_relative_to(root):
        raise ValueError("use a new folder separate from the archive")
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    parent = root / "guarded/segment-0001"
    before = journal.validated(parent)
    source = journal.native_input(parent, before, observer=root / "bin/observe")
    folder, meta = replay.sealed_input(root, 2, parent, before)
    results = {}
    for seed in pilot.SEEDS:
        path = dest / str(seed)
        path.mkdir()
        with TemporaryDirectory(dir=path) as staging:
            stage = Path(staging)
            replay.execute(
                source,
                folder,
                before,
                meta,
                stage,
                BINARY.resolve(),
                seed,
                replay.BLOCK,
                False,
                ARMS,
            )
            stage.rename(path / str(replay.BLOCK))
        info.run(root, path, offset=replay.BLOCK)
        results[str(seed)] = pilot.capture(path, replay.BLOCK, ARMS)
    return results


def verify(data):
    archive = read(pilot.ARCHIVE)
    check(set(data) == {str(seed) for seed in pilot.SEEDS}, "wrong starts")
    for seed in pilot.SEEDS:
        stage = data[str(seed)]
        prior = archive[str(seed)]
        base = prior["drift"]["summary"]
        s = stage["summary"]
        pilot.verify_stage(
            s, seed, {"journal": base["journal"], "framework": base["recorded_framework"]}, ARMS
        )
        pilot.verify_probe(stage, ARMS, seed, prior["first"]["panel"]["images"])
        probe = stage["probe"]
        check(
            probe["input_signature"] == prior["first"]["probe"]["input_signature"],
            "different sensory events",
        )
        arms = s["blocks"][0]["arms"]
        for arm in ARMS:
            row = arms[arm]
            if arm != "Fflat":
                check(
                    all(s[key][arm] == base[key][arm] for key in ("hashes", "branches", "initial"))
                    and row == base["blocks"][0]["arms"][arm]
                    and probe["arms"][arm] == prior["first"]["probe"]["arms"][arm],
                    "failed replay of published reference",
                )
        flat = arms["Fflat"]
        check(
            abs(flat["gate"] / replay.BLOCK - 0.65) < 1e-6
            and flat["concentration"] > 0
            and abs(flat["visual_roundoff"]) < 0.001
            and abs(
                flat["structure"]["weights"][0]
                - s["initial"]["Fflat"]["weights"][0]
                - sum(flat[k] for k in pilot.DELTA)
            )
            < 1e-8,
            "fixed gate or update differs",
        )
        print(seed, round(s["wall_seconds"], 2))
        for arm in ARMS:
            row = arms[arm]
            p = probe["arms"][arm]
            print(
                arm,
                round(row["gate"] / replay.BLOCK, 6),
                round(row["movement"], 4),
                round(row["structure"]["weights"][0], 4),
                row["core"] / replay.BLOCK,
                p["brightness"]["scores"]["core_pattern"]["correct"],
                p["sequence"][0]["core"]["correct"],
            )
        print(probe["gains"]["F_vs_Fflat"])


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "NEW_RUN"))
    args = parser.parse_args()
    evidence = collect(*args.collect) if args.collect else read(RESULT)
    verify(evidence)
    if args.collect:
        journal.store(RESULT, evidence)
