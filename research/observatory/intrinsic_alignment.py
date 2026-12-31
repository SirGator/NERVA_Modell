"""Descriptive timing control for previously silent contacts on the two Ecount forks."""

import argparse
import json
import math
import statistics
import subprocess
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from . import intrinsic_revival as revival
from . import journal
from .intrinsic_evidence import check, fingerprint, read

RESULT = Path(__file__).with_name("intrinsic-alignment.json.gz")
BINARY = Path("target/intrinsic-alignment/release/examples/intrinsic_alignment")
N = revival.replay.BLOCK


def collect(root, dest):
    evidence = read(revival.RESULT)
    data = {"source": fingerprint(evidence), "binary": journal.fingerprint(BINARY), "trials": []}
    root, dest = root.resolve(), dest.resolve()
    for number, trial in zip(revival.STAGES, evidence["trials"], strict=True):
        model, parent, folder, child = revival.source(root, number)
        expected = dest / str(number) / "Ecount"
        s = trial["summary"]
        check(
            parent["native"]["sha256"] == s["source"] and child["journal_sha256"] == s["journal"],
            "different trajectory",
        )
        with TemporaryDirectory() as work:
            frames = {}
            pending = parent["native"]["last_sent"]
            blocked = parent["native"].get("last_blocked_motion")
            inputs = []
            for row in islice(journal.entries(folder), N):
                check(
                    row["executed"] == pending
                    and row.get("blocked_feedback") == blocked
                    and row["end"] == (s["from"] + row["i"] + 1) * 50000,
                    "clock or feedback mismatch",
                )
                key = row["image"]
                if key not in frames:
                    path = Path(work) / f"{len(frames)}.ppm"
                    journal.restore_frame(folder, key, path)
                    frames[key] = path
                inputs.append(journal.observation(frames[key], pending, blocked))
                pending, blocked = row["sent"], row.get("blocked_motion")
            request = {
                "source": str(model),
                "expected": str(expected / "model.nvm"),
                "start": s["from"],
                "inputs": inputs,
                "inhibition": child["config"].get("blocked_motion_inhibition"),
            }
            trial_results = json.loads(
                subprocess.check_output([BINARY], input=journal.compact(request).encode())
            )
        check(
            journal.fingerprint(model) == s["source"]
            and journal.fingerprint(BINARY) == data["binary"]
            and journal.fingerprint(expected / "model.nvm") == s["hashes"]["Ecount"]
            and journal.fingerprint(expected / "branch.bin") == s["branches"]["Ecount"],
            "changed checkpoint or binary",
        )
        data["trials"].append(trial_results)
    return data


def comparison(values):
    original, *others = values
    return {
        "actual": original,
        "min": min(others),
        "median": statistics.median(others),
        "max": max(others),
        "at_least_actual": sum(v >= original for v in others),
        "at_most_actual": sum(v <= original for v in others),
    }


def verify(data):
    evidence = read(revival.RESULT)
    check(data["source"] == fingerprint(evidence), "unmatched Ecount data")
    for result, trial in zip(data["trials"], evidence["trials"], strict=True):
        s = trial["summary"]
        zeros = s["blocks"][0]["arms"]["Ecount"]["structure"]["zero_cohort"]
        shifts = result["shifts"]
        check(
            result["cohort"] == [[z[0], z[-1]] for z in zeros]
            and result["framework"] == s["framework"]
            and len(shifts) == N
            and shifts[0][0] == sum(r[-1] for r in zeros)
            and shifts[0][3:] == [sum(r[-1] > 0 for r in zeros), sum(r[-1] >= 0.01 for r in zeros)],
            "different cohort or unshifted result",
        )
        check(
            [r[0] for r in result["displaced"]] == [r[0] for r in zeros]
            and abs(
                sum(r[1] for r in result["displaced"]) - statistics.mean(r[0] for r in shifts[1:])
            )
            < 1e-8,
            "wrong mean over nonzero displacements",
        )
        check(0 <= result["max_error"] < 1e-6, "unexpected mean evidence residual")
        for weight, signed, bounds, on, above in shifts:
            check(
                0 <= above <= on <= len(zeros)
                and 0 <= weight <= 2 * on
                and math.isfinite(signed)
                and abs(weight - signed - bounds) < 1e-4,
                "unexplained shift result",
            )
        print(s["from"], "max error", result["max_error"])
        for k, values in zip(
            ("weights", "signed", "bounds", "positive", "above"),
            zip(*shifts, strict=True),
            strict=True,
        ):
            print(k, comparison(values))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "RUN"))
    args = parser.parse_args()
    data = collect(*args.collect) if args.collect else read(RESULT)
    verify(data)
    if args.collect:
        journal.store(RESULT, data)
