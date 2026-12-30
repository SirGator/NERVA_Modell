"""Collect the five short VGA runs on a private guest and retain only the model observations."""

import csv
import hashlib
import json
import lzma
import os
import subprocess
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .audit_visual_guest import evaluate

RESEARCH = Path(__file__).resolve().parents[1]
PROGRAM = RESEARCH / "target/release/nerva-vm"
ARCHIVE = Path(__file__).parent / "results/visual-guest.json.xz"
OPTIONS = (
    "smoke",
    "--steps",
    "40",
    "--seed",
    "42",
    "--architecture",
    "hippocampal",
    "--fixed-topology",
    "--hemispheres",
    "4",
    "--clusters",
    "4",
)
CONDITIONS = {
    "untapped": (),
    "auto": ("--learning-audit",),
    "carry": ("--learning-audit", "--learning-rule", "three-accumulated"),
    "quiet": ("--learning-audit", "--no-neuromodulation"),
    "pair": ("--learning-audit", "--learning-rule", "pair"),
}


def simulate(binary, directory, jobs=1, *, summaries=False):
    """Use only the disposable smoke guest. Each condition gets a new directory."""
    if not binary.is_file():
        raise ValueError(
            f"{binary} fehlt. Zuerst python3 -B -S -m sensory_model.build --vm ausführen."
        )
    directory.mkdir()

    def run(name):
        options = CONDITIONS[name]
        if summaries and name != "untapped":
            options += ("--learning-summary",)
        dest = directory / name
        subprocess.run(
            [
                RESEARCH.parent / "Modell/run-demo.sh",
                *OPTIONS,
                *options,
                "--output",
                dest.resolve(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            env=os.environ | {"NERVA_VM_BINARY": str(binary.resolve())},
        )

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(run, CONDITIONS))


def lines(directory, file):
    with (directory / file).open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


def population(directory, region, ids, codes):
    rows = lines(directory, region + "-activity.csv")
    field = "neuron" if region == "core" else "channel"
    if len(rows) != len(ids) * 40:
        raise ValueError("unmatched population size")
    result = []
    for i, row in enumerate(rows):
        frame, index = divmod(i, len(ids))
        if int(row["step"]) != frame or int(row[field]) != ids[index]:
            raise ValueError("invalid cell or step")
        if region == "motor" and row["qcode"] != codes[index]:
            raise ValueError("wrong motor map")
        if not index:
            result.append([])
        result[-1].append(int(row["spikes"]))
    return result


def collect(directory, name):
    """Read from a specific result directory. Never include a host path or screenshot."""
    report = json.loads((directory / "report.json").read_bytes())
    del report["output"]
    observed = name != "untapped"
    if lines(directory, "structure.csv"):
        raise ValueError("unexpected structural change")
    images = {
        hashlib.sha256((directory / file).read_bytes()).hexdigest()
        for file in ("first.ppm", "last.ppm", "current.ppm")
    }
    if len(images) != 1:
        raise ValueError("different VGA images")
    keys = lines(directory, "keyboard-layout.csv")
    if [int(v["channel"]) for v in keys] != list(range(105)):
        raise ValueError("different keyboard")
    codes = [v["qcode"] for v in keys]
    core = population(directory, "core", list(range(4096, 4352)), codes)
    motor = population(directory, "motor", list(range(105)), codes)
    ledger = directory / "learning.jsonl"
    if observed != ledger.is_file():
        raise ValueError("expected exactly four audited runs")
    if observed:
        with ledger.open() as src:
            audit = [json.loads(line) for line in src]
    else:
        audit = [None] * 40
        # The existing discovery run predates rule selection on the live CLI.
        # Its profile and modulation are already present in the report.
        for key in (
            "learning_rule",
            "requested_learning_rule",
            "weight_update_mode",
            "neuromodulation",
        ):
            if key in report:
                expected = {
                    "learning_rule": "ThreeFactor",
                    "requested_learning_rule": "Automatic",
                    "weight_update_mode": "DirectF32",
                    "neuromodulation": True,
                }
                if report.pop(key) != expected[key]:
                    raise ValueError("unexpected unobserved learning rule")
    frames = []
    for step, (row, c, m, a) in enumerate(
        zip(lines(directory, "trace.csv"), core, motor, audit, strict=True)
    ):
        if (
            int(row["step"]) != step
            or row["frame_changed"] != "false"
            or int(row["motor_spikes"]) != sum(m)
        ):
            raise ValueError("different input, motor count or step")
        frames.append(
            {
                "end": int(row["simulation_end_us"]),
                "input": int(row["sensory_spikes"]),
                "core": c,
                "motor": m,
                "changes": int(row["weight_changes"]),
                "keys": row["key"],
                "learning": a,
            }
        )
    return {"report": report, "screen": images.pop(), "keyboard": codes, "frames": frames}


def read(path):
    with lzma.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def save(path, data):
    if path.exists():
        if read(path) != data:
            raise ValueError("Archiv mit anderen Messwerten bereits vorhanden.")
        return
    blob = json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    packed = lzma.compress(blob, preset=5)
    with path.open("xb") as out:
        out.write(packed)


def main():
    parser = ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--simulate", type=Path, help="Fünf eigene VGA-Gäste in einem neuen Ergebnisordner starten"
    )
    source.add_argument("--sessions", type=Path, help="Fünf vorliegende Sitzungen zusammenfassen")
    parser.add_argument("--binary", type=Path, default=PROGRAM)
    parser.add_argument(
        "--jobs", type=int, choices=range(1, 6), default=1, help="Gäste gleichzeitig bei --simulate"
    )
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.simulate:
        simulate(args.binary, args.simulate, args.jobs)
    directory = args.sessions or args.simulate
    if directory:
        data = {name: collect(directory / name, name) for name in CONDITIONS}
        result = evaluate(data)
        save(args.archive, data)
    else:
        result = evaluate(read(args.archive))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
