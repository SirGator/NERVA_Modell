"""Audit local predictions against single-contact lesions on sealed-input copies."""

import argparse
import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import intrinsic_lesions as lesions
from . import intrinsic_resolution as resolution
from . import journal
from .intrinsic_evidence import check
from .line_history import read

BINARY = resolution.BINARY.with_name("intrinsic_contribution")
RESULT = Path(__file__).with_name("intrinsic-contribution.json.gz")
STATES = ("E", "Efine")
WINDOWS = (0, 1, 16, 31)


def collect(root, dest):
    root, dest = root.resolve(), dest.resolve()
    reference = read(resolution.RESULT)
    binary = journal.fingerprint(BINARY)

    def one(case):
        seed, arm = case
        with TemporaryDirectory() as work:
            folder = dest / seed / "1000"
            summary = read(folder / "summary.json")
            model = folder / arm / "model.nvm"
            check(
                summary == reference["stages"][seed]["summary"]
                and journal.fingerprint(model) == summary["hashes"][arm],
                "different resolution experiment",
            )
            inputs, inhibition, panel = lesions.panel(root, summary, Path(work))
            request = {
                "checkpoint": str(model),
                "seed": int(seed),
                "offset": summary["offset"],
                "inhibition": inhibition,
                "inputs": inputs,
            }
            result = json.loads(
                subprocess.check_output([BINARY], input=journal.compact(request).encode())
            )
            check(
                journal.fingerprint(BINARY) == binary
                and journal.fingerprint(model) == summary["hashes"][arm],
                "changed input or binary",
            )
            print(seed, arm, "completed", flush=True)
            return result | {"model": summary["hashes"][arm], "panel": panel}

    cases = [(seed, arm) for seed in reference["stages"] for arm in STATES]
    with ThreadPoolExecutor(max_workers=2) as pool:
        return {
            "runs": {
                f"{seed}-{arm}": result
                for (seed, arm), result in zip(cases, pool.map(one, cases), strict=True)
            },
            "binary": binary,
        }


def tally(rows, key):
    counts = Counter()
    for row in rows:
        measured = row["first"]
        predicted = row[key]
        if measured:
            counts["observed"] += 1
        if predicted:
            counts["predicted"] += 1
            if predicted in measured:
                counts["exact"] += 1
            elif measured:
                counts["wrong_time_cell_or_direction"] += 1
            else:
                counts["absent"] += 1
        elif measured:
            counts["missed"] += 1
        else:
            counts["neither"] += 1
    return dict(counts)


def verify(data):
    reference = read(resolution.RESULT)
    check(
        set(data["runs"]) == {f"{s}-{a}" for s in reference["stages"] for a in STATES}
        and len(data["binary"]) == 64,
        "missing trials",
    )
    for name, run in data["runs"].items():
        seed, arm = name.split("-")
        s = reference["stages"][seed]["summary"]
        check(
            run["horizon_us"] == 5000
            and run["framework"] == s["framework"]
            and run["model"] == s["hashes"][arm]
            and run["panel"]["journal"] == s["journal"]
            and run["panel"]["begin"] == 1000,
            "different checkpoint or input",
        )
        check(
            Counter((r["window"], r["inhibitory"], r["group"]) for r in run["rows"])
            == Counter(
                {(w, i, g): 12 for w in WINDOWS for i in (False, True) for g in ("middle", "high")}
            )
            and len({(r["window"], r["id"]) for r in run["rows"]}) == len(run["rows"]),
            "invalid or overlapping candidate samples",
        )
        for row in run["rows"]:
            start = (1000 + row["window"]) * 50_000 + 1
            check(
                row["start"] == start
                and row["arrivals"] > 0
                and row["mass"] > 0
                and row["tau"] > 0
                and row["cancelled"] >= 0
                and 256 <= row["target"] < 512,
                "invalid sampled edge",
            )
            frame = row["frame"]
            check(
                row["first"] == [x for x in frame["first"] if x[0] < start + 5000]
                and all(
                    row[k] == (frame[k] if frame[k] and frame[k][0] < start + 5000 else None)
                    for k in ("instant", "passive")
                ),
                "different short-window observation",
            )
            first = frame["first"]
            for prediction in (frame["instant"], frame["passive"]):
                if prediction is not None:
                    time, target, change = prediction
                    check(
                        start <= time < start + 50_000
                        and target == row["target"]
                        and change == (1 if row["inhibitory"] else -1),
                        "invalid prediction",
                    )
            if first:
                check(
                    first == sorted(first)
                    and all(
                        t == first[0][0] and start <= t < start + 50_000 and sign in (-1, 1)
                        for t, _, sign in first
                    ),
                    "invalid first divergence",
                )


def report(data):
    for name, run in data["runs"].items():
        for inhibitory in (False, True):
            rows = [r for r in run["rows"] if r["inhibitory"] == inhibitory]
            print(
                name,
                "inhibitory" if inhibitory else "excitatory",
                len(rows),
                [(key, tally(rows, key)) for key in ("instant", "passive")],
                "rebound gains",
                sorted({row["rebound"] for row in rows}),
            )
    all_rows = [r for run in data["runs"].values() for r in run["rows"]]
    for inhibitory in (False, True):
        for horizon in ("short", "frame"):
            rows = [
                r if horizon == "short" else r["frame"]
                for r in all_rows
                if r["inhibitory"] == inhibitory
            ]
            print(
                "combined",
                inhibitory,
                horizon,
                len(rows),
                [tally(rows, k) for k in ("instant", "passive")],
            )
    for inhibitory in (False, True):
        for group in ("middle", "high"):
            rows = [r for r in all_rows if r["inhibitory"] == inhibitory and r["group"] == group]
            print(
                inhibitory, group, len(rows), [tally(rows, key) for key in ("instant", "passive")]
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "RESOLUTION_RUNS"))
    parser.add_argument("--archive", type=Path, default=RESULT)
    args = parser.parse_args()
    data = collect(*args.collect) if args.collect else read(args.archive)
    verify(data)
    if args.collect:
        if args.archive.exists() and read(args.archive) != data:
            raise ValueError("the repeated trial differs")
        if not args.archive.exists():
            journal.store(args.archive, data)
    report(data)
