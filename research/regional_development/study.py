"""Reproduce degree-preserving Cortex→Relay development and matched controls."""

import argparse
import csv
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from native_context.study import LAB, assert_that
from ndm0.host import execute
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ORIGIN = LAB / "cortex_timing/results/confirm/observations.json.gz"
BINARY = LAB / "target/release/examples/regional_development"
SEEDS = (90331, 90332)
FAMILIES = range(90341, 90345)
ARMS = ("adaptive", "fixed", "random")


def collect():
    records = runner.load(ORIGIN)["records"]
    index = {(r["seed"], r["family"]): r for r in records}
    inputs = []
    for seed, family in product(SEEDS, FAMILIES):
        row = index[seed, family]
        source = row["result"]
        assert_that(
            row["cost"]["exit"] == 0 and runner.digest(source) == row["sha"],
            "Cortex source changed",
        )
        subset = [
            a
            for a in source["arms"]
            if a["weights"] == "initial" and a["regime"] == "delay_lane"
        ]
        assert_that(len(subset) == 1, "Missing source arm")
        traces = {
            k: [
                [event for event in s["spikes"] if event[0] < 4000]
                for s in subset[0][k]
            ]
            for k in ("references", "probes")
        }
        inputs.append(
            {"seed": seed, "family": family, "sha": row["sha"], "traces": traces}
        )
    return inputs


def request(inputs):
    seed, family = inputs["seed"], inputs["family"]
    rng = Random(family + seed * 1013 + 90617)
    ports = rng.sample(range(96), 96)
    traces = {
        label: [sorted((t, ports[i]) for t, i in p) for p in wave]
        for label, wave in inputs["traces"].items()
    }
    training = [
        traces["references"][i] for _ in range(24) for i in rng.sample(range(4), 4)
    ]
    return {
        "seed": seed + 900000,
        "exposure": training,
        "probes": traces["references"] + traces["probes"],
    }


def measure(inputs):
    job = request(inputs)
    native, cost = execute(job, 120, BINARY)
    assert_that(native is not None, f"Native history failed {cost}")
    assert_that(
        [native["cells"], native["contacts"]] == [216, 1920], "Graph budget changed"
    )
    initial = native["adaptive"]["initial"]
    degree = Counter(j for row in initial for j in row)
    for arm in ARMS:
        sample = native[arm]
        final = sample["final"]
        assert_that(sample["initial"] == initial, "Starting graph differs")
        assert_that(
            len(final) == 120 and all(len(set(r)) == 16 for r in final),
            "Incoming degree differs",
        )
        assert_that(
            Counter(j for r in final for j in r) == degree, "Outgoing degree differs"
        )
        assert_that(len(sample["probes"]) == 8, "Missing frozen probe")
    adapt, ctrl = [native[k]["swaps"] for k in ("adaptive", "random")]
    assert_that(
        [s[:2] for s in adapt] == [s[:2] for s in ctrl],
        "Random relocation resource differs",
    )
    assert_that(
        not native["fixed"]["swaps"] and native["fixed"]["final"] == initial,
        "Fixed graph changed",
    )
    return {
        "seed": inputs["seed"],
        "family": inputs["family"],
        "request": runner.digest(job),
        "native_hash": runner.digest(native),
        "native": native,
    }


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else None


def codes(trace, timed):
    if timed:
        return {(t // 250, i) for t, i in trace}
    return {i for _, i in trace}


def labels(probes, timed):
    reference, tests = [
        [codes(t, timed) for t in wave] for wave in (probes[:4], probes[4:])
    ]
    outputs = []
    for i, t in enumerate(tests):
        values = [jaccard(t, ref) for ref in reference]
        if any(s is None for s in values):
            outputs.append(False)
            continue
        margin = values[i] - max(s for j, s in enumerate(values) if i != j)
        outputs.append(margin > 0)
    return outputs


def analyze(records):
    sessions = []
    for r in records:
        native = r["native"]
        reference = labels(native["fixed"]["probes"], True)
        for arm in ARMS:
            current = native[arm]
            swapped = current["swaps"]
            probe = current["probes"][4:]
            timed = labels(current["probes"], True)
            cells = labels(current["probes"], False)
            sessions.append(
                {
                    "seed": r["seed"],
                    "family": r["family"],
                    "arm": arm,
                    "swaps": len(swapped),
                    "evidence_delta": sum(s[7] + s[9] - s[6] - s[8] for s in swapped),
                    "changed_slots": sum(
                        a != b
                        for x, y in zip(
                            current["initial"], current["final"], strict=True
                        )
                        for a, b in zip(x, y, strict=True)
                    ),
                    "silent": sum(not p for p in probe),
                    "pulse_count": sum(len(p) for p in probe),
                    "distinct_timed": len({frozenset(codes(p, True)) for p in probe}),
                    "distinct_carriers": len(
                        {frozenset(codes(p, False)) for p in probe}
                    ),
                    "correct_timed": sum(timed),
                    "correct_carriers": sum(cells),
                    "lost_timed": sum(
                        a and not b for a, b in zip(reference, timed, strict=True)
                    ),
                    "gained_timed": sum(
                        b and not a for a, b in zip(reference, timed, strict=True)
                    ),
                }
            )
    cohorts = {a: [r for r in sessions if r["arm"] == a] for a in ARMS}
    keys = [k for k in sessions[0] if k not in ("seed", "family", "arm")]
    summary = [
        {
            "arm": a,
            "pairs": len(rs),
            "trials": 4 * len(rs),
            **{k: sum(r[k] for r in rs) for k in keys},
        }
        for a, rs in cohorts.items()
    ]
    adaptive = crossed(cohorts["adaptive"], lambda r: r["correct_timed"] / 4)
    effects = []
    for control in ("fixed", "random"):
        rival = crossed(cohorts[control], lambda r: r["correct_timed"] / 4)
        delta, low, high = interval(adaptive - rival)
        effects.append(
            {
                "control": control,
                "effect": delta,
                "lower95": low,
                "upper95": high,
                "passes": delta >= 0.1 and low > 0,
            }
        )
    return {"summary.csv": summary, "sessions.csv": sessions, "effects.csv": effects}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    saved = RESULTS / "observations.json.gz"
    if args.command == "run":
        assert_that(not saved.exists(), "Use a fresh result target")
        inputs = collect()
    else:
        original = runner.load(saved)
        inputs = original["inputs"]
        assert_that(original["origin_sha"] == checksum(ORIGIN), "Visual inputs changed")
        for path, digest in original["sources"].items():
            assert_that(checksum(LAB / path) == digest, f"Source changed {path}")
    if args.command == "verify":
        records = original["records"]
    else:
        binary = checksum(BINARY)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            records = list(pool.map(measure, inputs))
        assert_that(checksum(BINARY) == binary, "Binary changed during native run")
        if args.command == "replay":
            assert_that(original["records"] == records, "Native replay differs")
    assert_that(
        [(x["seed"], x["family"]) for x in inputs] == list(product(SEEDS, FAMILIES)),
        "Cohort differs",
    )
    tables = analyze(records)
    if args.command == "run":
        sources = (
            HERE / "PLAN.md",
            Path(__file__),
            LAB / "examples/regional_development.rs",
        )
        runner.save(
            saved,
            {
                "inputs": inputs,
                "origin_sha": checksum(ORIGIN),
                "sources": {str(p.relative_to(LAB)): checksum(p) for p in sources},
                "D_binary": binary,
                "records": records,
            },
        )
        for name, rows in tables.items():
            write(RESULTS / name, rows)
    else:
        for name, rows in tables.items():
            with (RESULTS / name).open(newline="", encoding="utf-8") as file:
                table = csv.DictReader(file)
                actual = list(table)
                assert_that(
                    actual == [{k: str(v) for k, v in r.items()} for r in rows],
                    f"Table changed {name}",
                )
    print(
        f"{args.command}: verified {len(records) * len(ARMS)} native structural histories"
    )


if __name__ == "__main__":
    main()
