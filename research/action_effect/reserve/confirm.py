"""Confirm the fixed 0.84 recall threshold on new paired native starts."""

from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from action_effect.study import BINARY, assert_that
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum

from .study import ARMS, PHASES, measure

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = HERE / "confirm"
SEEDS = range(91311, 91317)
FAMILIES = range(91371, 91375)
THRESHOLDS = ("1.00", "0.84")


def cases():
    return list(product(SEEDS, FAMILIES, ARMS))


def complete(group):
    return int(
        all(
            p["choice"] == p["expected"] and (p["expected"] >= 0 or not p["spikes"])
            for p in group
        )
    )


def phenotype(group):
    active = [p for p in group if p["expected"] >= 0]
    assert_that(len(active) == 4, "Missing contextual probes")
    return {
        "complete": complete(group),
        "correct": sum(p["choice"] == p["expected"] for p in active),
        "wrong": sum(0 <= p["choice"] != p["expected"] for p in active),
        "silent": sum(not any(p["counts"]) for p in active),
        "isolated_active": sum(p["expected"] < 0 and bool(p["spikes"]) for p in group),
    }


def summarize(records):
    assert_that(
        [(r["seed"], r["family"], r["arm"]) for r in records] == cases(),
        "Incomplete design",
    )
    index = {(r["seed"], r["family"], r["arm"]): r for r in records}
    graphs = {}
    summary = []
    pairs = []
    for r in records:
        seed, family = r["seed"], r["family"]
        assert_that(graphs.setdefault(seed, r["graph"]) == r["graph"], "Graph changed")
        if r["arm"] != "normal":
            continue
        inverted = index[seed, family, "swapped"]
        reference = r["probes"]["after:1.00"]
        treatment = r["probes"]["after:0.84"]
        reverse = inverted["probes"]["after:0.84"]
        additional_wrong = 0
        for a, b, c in zip(reference, treatment, reverse, strict=True):
            assert_that(
                a["identity"] == b["identity"] == c["identity"],
                "Unpaired effect probes",
            )
            if b["expected"] < 0:
                assert_that(c["expected"] < 0, "Isolated direction changed")
                continue
            assert_that(
                b["expected"] == a["expected"] and b["expected"] == 1 - c["expected"],
                "Unmatched physical inversion",
            )
            additional_wrong += int(
                b["choice"] >= 0
                and b["choice"] != b["expected"]
                and (a["choice"] < 0 or a["choice"] == a["expected"])
            )
        old, selected, swapped = (
            complete(reference),
            complete(treatment),
            complete(reverse),
        )
        pairs.append(
            {
                "seed": seed,
                "family": family,
                "baseline": old,
                "selected": selected,
                "swapped": swapped,
                "both_directions": selected * swapped,
                "new_wrong": additional_wrong,
            }
        )
    for arm, phase, threshold in product(ARMS, PHASES, THRESHOLDS):
        cohort = [
            phenotype(r["probes"][f"{phase}:{threshold}"])
            for r in records
            if r["arm"] == arm
        ]
        summary.append(
            {
                "arm": arm,
                "phase": phase,
                "threshold": threshold,
                "sessions": len(cohort),
                **{k: sum(row[k] for row in cohort) for k in cohort[0]},
            }
        )
    counts = {(r["arm"], r["phase"], r["threshold"]): r for r in summary}
    pre = counts["normal", "before", "0.84"]["complete"]
    frozen = counts["frozen", "after", "0.84"]["complete"]
    isolated = sum(r["isolated_active"] for r in summary if r["threshold"] == "0.84")
    new_wrong = sum(p["new_wrong"] for p in pairs)
    gained = sum(p["selected"] > p["baseline"] for p in pairs)
    lost = sum(p["selected"] < p["baseline"] for p in pairs)
    total = sum(p["selected"] for p in pairs)
    paired = crossed(pairs, lambda r: r["selected"] - r["baseline"])
    pp, low, high = (round(100 * x, 6) for x in interval(paired))
    decision = {
        "threshold": "0.84",
        "sessions": len(pairs),
        "complete": total,
        "baseline_complete": sum(p["baseline"] for p in pairs),
        "gained": gained,
        "lost": lost,
        "complete_gain": gained - lost,
        "paired_gain_pp": pp,
        "paired_ci95_pp": [low, high],
        "pre": pre,
        "frozen": frozen,
        "new_wrong": new_wrong,
        "isolated_active": isolated,
        "inversion_complete": sum(p["both_directions"] for p in pairs),
        "passed": total >= 12
        and gained - lost >= 6
        and pre <= 1
        and frozen <= 1
        and not new_wrong
        and not isolated,
    }
    return {"summary.csv": summary, "pairs.csv": pairs}, decision


def run(command):
    saved = OUT / "observations.json.gz"
    if command == "run":
        assert_that(not saved.exists(), "Use a fresh result target")
    else:
        archive = runner.load(saved)
        for path, digest in archive["sources"].items():
            assert_that(checksum(LAB / path) == digest, f"Source changed {path}")
    if command == "verify":
        records = archive["records"]
    else:
        binary = checksum(BINARY)
        with ThreadPoolExecutor(max_workers=6) as pool:
            records = list(pool.map(measure, cases()))
        assert_that(checksum(BINARY) == binary, "Native runtime changed")
        if command == "replay":
            assert_that(
                records == archive["records"],
                "Native reserve confirmation replay differs",
            )
    tables, decision = summarize(records)
    if command == "run":
        paths = (
            HERE / "CONFIRM.md",
            Path(__file__),
            HERE / "study.py",
            LAB / "action_effect/study.py",
            LAB / "examples/action_effect.rs",
        )
        runner.save(
            saved,
            {
                "D_binary": binary,
                "sources": {str(p.relative_to(LAB)): checksum(p) for p in paths},
                "records": records,
            },
        )
        for name, rows in tables.items():
            write(OUT / name, rows)
        runner.save(OUT / "decision.json", decision)
    else:
        assert_that(
            decision == runner.load(OUT / "decision.json"), "Confirmation gate changed"
        )
        with TemporaryDirectory() as temp:
            for name, rows in tables.items():
                target = Path(temp) / name
                write(target, rows)
                assert_that(
                    target.read_bytes() == (OUT / name).read_bytes(),
                    f"Table changed {name}",
                )
    print(len(records), "independent paired native histories", decision)
