"""Run and audit the native context experiment."""

import argparse
import csv
import platform
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from ndm0.host import execute
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum

from .schedule import ARMS, MODES, PHASES, request, response

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
CORE = LAB.parents[1] / "NERVA"
BIN = LAB / "target/release/examples/link_learning"
SERIES = (
    (range(900001, 900007), range(91101, 91105)),
    (range(900011, 900017), range(91111, 91115)),
)
CELLS = 256
DEGREE = 64
LIMIT = 90


def design():
    for index, (seeds, families) in enumerate(SERIES, start=1):
        for seed, family, arm in product(seeds, families, ARMS):
            yield index, seed, family, arm


def assert_that(condition, message):
    if not condition:
        raise ValueError(message)


def measure(spec):
    series, seed, family, arm = spec
    job, probes, outputs = request(seed, family, arm)
    native, cost = execute(job, LIMIT, BIN)
    assert_that(native is not None, f"Native history failed {spec} {cost}")
    contacts = native["src"]
    assert_that(len(contacts) == CELLS * DEGREE, f"Contact budget changed {spec}")
    for post in range(CELLS):
        assert_that(
            len(set(contacts[post * DEGREE : (post + 1) * DEGREE])) == DEGREE
            and all(
                0 <= i < CELLS and i != post
                for i in contacts[post * DEGREE : (post + 1) * DEGREE]
            ),
            f"Contact incidence changed {spec}",
        )
    assert_that(
        len(native["events"]) == len(job["frames"]), f"Frame count changed {spec}"
    )
    assert_that(
        all(f["muted"] == 0 for f in native["events"]), f"Unexpected cut {spec}"
    )
    assert_that(
        arm != "frozen" or not native["changed"], f"Frozen rules changed weights {spec}"
    )

    rows = []
    for frame, phase, mode, context, expected in probes:
        observed = native["events"][frame]
        spikes = observed["spikes"]
        assert_that(observed["changes"] == 0, f"Probe updated weights {spec}")
        counts, choice = response(spikes, outputs)
        outputs_due = mode in ("joint", "early_context", "partial")
        rows.append(
            {
                "phase": phase,
                "mode": mode,
                "context": context,
                "expected": expected if outputs_due else -1,
                "output0": counts[0],
                "output1": counts[1],
                "choice": choice,
                "correct": choice == expected if outputs_due else choice < 0,
            }
        )
    return {
        "series": series,
        "seed": seed,
        "family": family,
        "arm": arm,
        "cost": cost,
        "budgets": {"cells": CELLS, "contacts": len(contacts)},
        "wiring_sha": runner.digest([contacts, native["inh"]]),
        "request_sha": runner.digest(job),
        "native_sha": runner.digest(native),
        "weight_changes": len(native["changed"]),
        "probes": rows,
    }


def metadata(workers):
    paths = [
        HERE / "PLAN.md",
        Path(__file__),
        HERE / "schedule.py",
        LAB / "examples/link_learning.rs",
        LAB / "Cargo.toml",
        LAB / "Cargo.lock",
        LAB / "neural_scaling/runner.py",
        LAB / "neural_scaling/fit_models.py",
        LAB / "ndm0/host.py",
        LAB / "temporal_access/study.py",
        LAB / "selectivity/tables.py",
        CORE / "Cargo.toml",
        *(CORE / "src").rglob("*.rs"),
    ]
    return {
        "commits": {
            name: subprocess.check_output(
                ["git", "-C", CORE.parent / name, "rev-parse", "HEAD"], text=True
            ).strip()
            for name in runner.REPOS
        },
        "sources": {str(f.relative_to(CORE.parent)): checksum(f) for f in paths},
        "binary_sha": checksum(BIN),
        "workers": workers,
        "python": platform.python_version(),
        "native": subprocess.check_output(["rustc", "-V"], text=True).strip(),
        "build": "cargo build --offline --locked --release --example link_learning",
        "wall_limit_s": LIMIT,
    }


def validate(archive):
    meta = archive["manifest"]
    for path, digest in meta["sources"].items():
        assert_that(checksum(CORE.parent / path) == digest, f"Source changed {path}")
    records = archive["records"]
    graph = {}
    actual = []
    for r in records:
        seed, family, arm = r["seed"], r["family"], r["arm"]
        actual.append((r["series"], seed, family, arm))
        assert_that(
            r["cost"]["exit"] == 0, f"Native failure recorded {seed, family, arm}"
        )
        assert_that(
            r["budgets"] == {"cells": CELLS, "contacts": CELLS * DEGREE},
            "Budget changed",
        )
        assert_that(
            graph.setdefault(seed, r["wiring_sha"]) == r["wiring_sha"], "Graph changed"
        )
        job, _, _ = request(seed, family, arm)
        assert_that(runner.digest(job) == r["request_sha"], "Native input changed")
    assert_that(actual == list(design()), "Missing records or order changed")


def aggregate(archive):
    grouped = []
    for r in archive["records"]:
        key = {k: r[k] for k in ("series", "seed", "family", "arm")}
        for phase in PHASES:
            rows = [x for x in r["probes"] if x["phase"] == phase]
            row = {**key, "phase": phase}
            for mode in MODES:
                seen = [x for x in rows if x["mode"] == mode]
                row[mode] = int(all(x["correct"] for x in seen))
            row["conjunction"] = int(
                all(row[k] for k in ("joint", "context_only", "cue_only", "empty"))
            )
            row["abstain"] = sum(x["choice"] < 0 for x in rows if x["mode"] == "joint")
            row["output_silent"] = sum(
                x["output0"] == x["output1"] == 0 for x in rows if x["mode"] == "joint"
            )
            row["wrong"] = sum(
                x["choice"] >= 0 and not x["correct"]
                for x in rows
                if x["mode"] == "joint"
            )
            grouped.append(row)

    summaries = []
    gates = []
    for series, phase, arm in product((1, 2), PHASES, ARMS):
        rows = [
            r
            for r in grouped
            if (r["series"], r["phase"], r["arm"]) == (series, phase, arm)
        ]
        totals = Counter()
        for row in rows:
            totals.update(
                {
                    k: row[k]
                    for k in (
                        *MODES,
                        "conjunction",
                        "abstain",
                        "output_silent",
                        "wrong",
                    )
                }
            )
        summaries.append(
            {
                "series": series,
                "phase": phase,
                "arm": arm,
                "sessions": len(rows),
                **totals,
            }
        )
    for series, phase in product((1, 2), PHASES):
        arm_groups = {
            k: [
                r
                for r in grouped
                if (r["series"], r["phase"], r["arm"]) == (series, phase, k)
            ]
            for k in ARMS
        }
        local = arm_groups["learned"]
        baseline = crossed(local, lambda r: r["joint"])
        for control in ("frozen", "unpaired", "early_context"):
            if control == "early_context":
                opponent = crossed(local, lambda r: r["early_context"])
            else:
                opponent = crossed(arm_groups[control], lambda r: r["joint"])
            delta, lower, upper = interval(baseline - opponent)
            gates.append(
                {
                    "series": series,
                    "phase": phase,
                    "comparison": control,
                    "effect": delta,
                    "lower95": lower,
                    "upper95": upper,
                    "passes": baseline.mean() >= 0.5 and delta >= 0.2 and lower > 0,
                }
            )
        swapped = crossed(arm_groups["swapped"], lambda r: r["joint"])
        gates.append(
            {
                "series": series,
                "phase": phase,
                "comparison": "double_reversal",
                "effect": (baseline * swapped).mean(),
                "lower95": "",
                "upper95": "",
                "passes": (baseline * swapped).mean() >= 0.5,
            }
        )
        conjunction = crossed(local, lambda r: r["conjunction"])
        gates.append(
            {
                "series": series,
                "phase": phase,
                "comparison": "conjunction",
                "effect": conjunction.mean(),
                "lower95": "",
                "upper95": "",
                "passes": conjunction.mean() >= 0.5,
            }
        )
    return summaries, gates


def verify(archive, target):
    validate(archive)
    expected = aggregate(archive)
    for name, rows in zip(("summary.csv", "gates.csv"), expected, strict=True):
        with (target / name).open(newline="", encoding="utf-8") as file:
            table = csv.DictReader(file)
            actual = tuple(table)
            assert_that(
                tuple(rows[0]) == tuple(table.fieldnames), f"Changed header {name}"
            )
        assert_that(
            tuple({k: str(v) for k, v in r.items()} for r in rows) == actual,
            f"Changed table {name}",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    path = args.out / "observations.json.gz"
    if args.command == "verify":
        verify(runner.load(path), args.out)
    else:
        meta = metadata(args.workers)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            records = list(pool.map(measure, design()))
        assert_that(
            checksum(BIN) == meta["binary_sha"],
            "Native binary changed during execution",
        )
        archive = {"manifest": meta, "records": records}
        if args.command == "replay":
            original = runner.load(path)
            verify(original, args.out)
            for x, y in zip(archive["records"], original["records"], strict=True):
                assert_that(
                    {k: v for k, v in x.items() if k != "cost"}
                    == {k: v for k, v in y.items() if k != "cost"},
                    "Deterministic replay changed",
                )
        else:
            assert_that(not path.exists(), "Use a fresh output directory")
            args.out.mkdir(parents=True, exist_ok=True)
            data = aggregate(archive)
            runner.save(path, archive)
            write(args.out / "summary.csv", data[0])
            write(args.out / "gates.csv", data[1])
            verify(archive, args.out)
    print(f"{args.command}: verified {len(list(design()))} native histories")


if __name__ == "__main__":
    main()
