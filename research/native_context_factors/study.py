"""Measure physical dose, carrier overlap, and timing for C→D follow-up."""

import argparse
import csv
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from native_context.schedule import response
from native_context.study import BIN, CELLS, DEGREE, LAB, LIMIT, assert_that
from ndm0.host import execute
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum

from .schedule import DOSES, OVERLAPS, TIMINGS, request

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SEEDS = range(92041, 92047)
FAMILIES = range(92201, 92205)
BUDGET = [CELLS, CELLS * DEGREE]


def design():
    return product(SEEDS, FAMILIES, DOSES, OVERLAPS, TIMINGS, (True, False))


def measure(spec):
    seed, family, dose, overlap, timing, learned = spec
    job, probes, outputs, contexts = request(*spec)
    sets = [{i for _, i in pulses} for pulses in contexts]
    assert_that(
        all(len(p) == len(s) == dose for p, s in zip(contexts, sets, strict=True)),
        "Dose changed",
    )
    assert_that(len(sets[0] & sets[1]) * 100 == dose * overlap, "Overlap changed")
    assert_that(
        Counter(t for t, _ in contexts[0]) == Counter(t for t, _ in contexts[1]),
        "Time histogram changed",
    )

    result, cost = execute(job, LIMIT, BIN)
    assert_that(result is not None, f"Native history failed {spec} {cost}")
    contacts = result["src"]
    assert_that(
        len(contacts) == BUDGET[1] and set(contacts) == set(range(CELLS)),
        "Budget changed",
    )
    assert_that(len(result["events"]) == len(job["frames"]), "Frame count changed")
    assert_that(all(p["muted"] == 0 for p in result["events"]), "Contact state changed")
    assert_that(learned or not result["changed"], "Frozen weights changed")

    events = []
    for frame, phase, mode, context, expected in probes:
        native = result["events"][frame]
        assert_that(native["changes"] == 0, "Probe weights changed")
        counts, pick = response(native["spikes"], outputs)
        events.append([phase, mode, context, expected, pick, *counts])
    return {
        "seed": seed,
        "family": family,
        "dose": dose,
        "overlap": overlap,
        "timing": timing,
        "learned": learned,
        "graph": runner.digest([contacts, result["inh"]]),
        "native": runner.digest(result),
        "request": runner.digest(job),
        "signals_distinct": contexts[0] != contexts[1],
        "budget": BUDGET,
        "probes": events,
    }


def calls(rows, phase, mode):
    return [p for p in rows["probes"] if tuple(p[:2]) == (phase, mode)]


def success(r, phase, mode):
    p = calls(r, phase, mode)
    assert_that(len(p) == (1 if mode in ("cue", "blank") else 2), "Missing probe")
    return int(all(q[3] == q[4] for q in p))


def conjunction(r):
    return int(all(success(r, "after", k) for k in ("full", "alone", "cue", "blank")))


def describe(records):
    lattice = {}
    graphs = {}
    for r in records:
        seed = r["seed"]
        assert_that(
            graphs.setdefault(seed, r["graph"]) == r["graph"],
            "One graph per seed required",
        )
        k = r["dose"], r["overlap"], r["timing"], r["learned"]
        lattice.setdefault(k, []).append(r)
    summaries = []
    for k in product(DOSES, OVERLAPS, TIMINGS, (True, False)):
        rows = lattice[k]
        raw = [event for r in rows for event in calls(r, "after", "full")]
        trials = len(raw)
        summaries.append(
            {
                **dict(zip(("dose", "overlap", "timing", "learned"), k, strict=True)),
                "pairs": len(rows),
                "distinguishable": sum(r["signals_distinct"] for r in rows),
                "before_correct": sum(success(r, "before", "full") for r in rows),
                "after_correct": sum(success(r, "after", "full") for r in rows),
                "jitter_correct": sum(success(r, "after", "jitter") for r in rows),
                "conjunction": sum(conjunction(r) for r in rows),
                "correct_probes": sum(x[3] == x[4] for x in raw),
                "abstain_probes": sum(x[4] < 0 for x in raw),
                "wrong_probes": sum(x[4] >= 0 and x[3] != x[4] for x in raw),
                "probe_count": trials,
            }
        )

    def matrix(key):
        return crossed(lattice[key], lambda r: success(r, "after", "full"))

    effects = []

    def contrast(factor, current, previous):
        new = matrix(current)
        delta, low, high = interval(new - matrix(previous))
        keys = ("dose", "overlap", "timing", "learned")
        row = dict(zip(keys, current, strict=True))
        row.update(
            {f"base_{k}": value for k, value in zip(keys, previous, strict=True)}
        )
        effects.append(
            {
                "factor": factor,
                **row,
                "effect": delta,
                "lower95": low,
                "upper95": high,
                "functional_gate": new.mean() >= 0.5 and low > 0
                if factor == "plasticity"
                else "",
            }
        )

    for n, o, t in product(DOSES, OVERLAPS, TIMINGS):
        contrast("plasticity", (n, o, t, True), (n, o, t, False))
    for o, t in product(OVERLAPS, TIMINGS):
        contrast("dose", (24, o, t, True), (8, o, t, True))
    for n, t in product(DOSES, TIMINGS):
        contrast("overlap", (n, 100, t, True), (n, 0, t, True))
    for n, o in product(DOSES, OVERLAPS):
        contrast("phase", (n, o, "swapped_phase", True), (n, o, "split", True))
    return {"summary.csv": summaries, "effects.csv": effects}


def verify(archive, target):
    expected = list(design())
    keys = ("seed", "family", "dose", "overlap", "timing", "learned")
    assert_that(
        [tuple(r[k] for k in keys) for r in archive["records"]] == expected,
        "Cases changed",
    )
    for path, digest in archive["sources"].items():
        assert_that(checksum(LAB / path) == digest, f"Source changed {path}")
    for path, rows in describe(archive["records"]).items():
        with (target / path).open(newline="", encoding="utf-8") as file:
            table = csv.DictReader(file)
            actual = list(table)
            assert_that(table.fieldnames == list(rows[0]), f"Header changed {path}")
        assert_that(
            actual == [{k: str(v) for k, v in r.items()} for r in rows],
            f"Table changed {path}",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--out", type=Path, default=RESULTS)
    args = parser.parse_args()
    saved = args.out / "observations.json.gz"
    if args.command in ("verify", "replay"):
        original = runner.load(saved)
        verify(original, args.out)
    if args.command != "verify":
        binary_before = checksum(BIN)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            records = list(pool.map(measure, design()))
        assert_that(checksum(BIN) == binary_before, "Binary changed during native runs")
        if args.command == "replay":
            assert_that(original["records"] == records, "Native repeat differed")
        else:
            assert_that(not saved.exists(), "Initial archive exists")
            paths = (
                HERE / "PLAN.md",
                HERE / "schedule.py",
                Path(__file__),
                LAB / "examples/link_learning.rs",
                LAB / "native_context/schedule.py",
                LAB / "native_context/study.py",
            )
            archive = {
                "native_sha": binary_before,
                "sources": {str(p.relative_to(LAB)): checksum(p) for p in paths},
                "records": records,
            }
            args.out.mkdir(parents=True, exist_ok=True)
            runner.save(saved, archive)
            for path, rows in describe(records).items():
                write(args.out / path, rows)
            verify(archive, args.out)
    print(f"{args.command}: verified {len(list(design()))} native histories")


if __name__ == "__main__":
    main()
