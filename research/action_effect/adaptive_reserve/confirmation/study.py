"""Confirm local threshold adaptation on held-out graphs and stimulus orders."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from action_effect.adaptive_reserve.study import PHASES, complete, probes
from action_effect.study import assert_that, request
from ndm0.host import execute
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
OUT = HERE / "results"
BINARY = LAB / "target/release/nerva-action-adaptive-confirmation"
SEEDS = range(91411, 91417)
FAMILIES = range(91471, 91475)
COMPARISONS = ("disabled", "fixed084", "synchronous")
NORMAL_RULES = ("local", *COMPARISONS)


def design():
    return list(product(SEEDS, FAMILIES, ("normal", "frozen")))


def physical(history):
    return [(x["executed"], x["effect"]) for x in history]


def measure(case):
    seed, family, arm = case
    job = request(seed, family, True, arm)
    native, cost = execute(job, 120, BINARY)
    assert_that(native is not None, f"Native confirmation failed {case}: {cost}")
    assert_that((native["cells"], len(native["edges"])) == (208, 5648), "Budget differs")
    acquisition = native["acquisition"]
    assert_that(
        len(acquisition) == len(job["exposure"]) == 64
        and all(r["feedback"] for r in acquisition)
        and [r["executed"] for r in acquisition] == [m for _, m in job["exposure"]],
        "Missing physical action-effect experience",
    )
    if arm == "frozen":
        assert_that(not any(r["changes"] for r in acquisition), "Frozen weights changed")

    conditions = dict(native["arms"])
    assert_that(
        tuple(conditions) == (NORMAL_RULES if arm == "normal" else ("local",)),
        "Unexpected comparison arms",
    )
    local = conditions["local"]
    summary = {}
    for rule, r in conditions.items():
        history = r["history"]
        assert_that(
            len(history) == 64
            and all(not x["feedback"] and not x["changes"] for x in history)
            and physical(history) == physical(local["history"]),
            "Action exposure changed by arm",
        )
        assert_that(
            len(r["idle"]) == 25 and len(r["schedule"]) == 89,
            "Incomplete adjustment timeline",
        )
        for field in ("thresholds", "retained_thresholds"):
            assert_that(
                len(r[field]) == 32
                and all(0.839999 <= x <= 1.040001 for x in r[field]),
                "Threshold leaves prespecified range",
            )
        if rule == "synchronous":
            assert_that(
                r["schedule"] == local["schedule"]
                and len(set(r["thresholds"])) == len(set(r["retained_thresholds"])) == 1,
                "Synchronous arm missed the paired local time course",
            )
        summary[rule] = {
            "probes": {p: probes(r[p]) for p in PHASES},
            "thresholds": r["thresholds"],
            "retained_thresholds": r["retained_thresholds"],
            "schedule": r["schedule"],
            "history": r["history"],
            "idle": r["idle"],
        }
    return {
        "seed": seed,
        "family": family,
        "arm": arm,
        "graph": runner.digest(native["edges"]),
        "request": runner.digest(job),
        "native": runner.digest(native),
        "acquisition": acquisition,
        "untrained": probes(native["untrained"]),
        "rules": summary,
    }


def phase_data(record, rule, phase):
    return record["rules"][rule]["probes"][phase]


def wrong(probe):
    return probe["expected"] >= 0 and probe["choice"] >= 0 and probe["choice"] != probe["expected"]


def report(records):
    assert_that(
        [(r["seed"], r["family"], r["arm"]) for r in records] == design(),
        "Held-out cohort differs",
    )
    graphs = {}
    for r in records:
        seed, graph = r["seed"], r["graph"]
        assert_that(graphs.setdefault(seed, graph) == graph, "Graph changed across arms")
    sums, pairs = [], []
    for arm, rule in (
        *(("normal", name) for name in NORMAL_RULES),
        ("frozen", "local"),
    ):
        cohort = [r for r in records if r["arm"] == arm]
        for phase in PHASES:
            sets = [phase_data(r, rule, phase) for r in cohort]
            trials = [p for group in sets for p in group if p["expected"] >= 0]
            thresholds = [
                v
                for r in cohort
                for v in r["rules"][rule][
                    "retained_thresholds" if phase == "retained" else "thresholds"
                ]
            ]
            sums.append(
                {
                    "acquisition": arm,
                    "rule": rule,
                    "phase": phase,
                    "sessions": len(sets),
                    "complete": sum(complete(g) for g in sets),
                    "trials": len(trials),
                    "correct": sum(p["choice"] == p["expected"] for p in trials),
                    "wrong": sum(wrong(p) for p in trials),
                    "silent": sum(not any(p["counts"]) for p in trials),
                    "isolated_spikes": sum(p["isolated_spikes"] for g in sets for p in g),
                    "final_threshold_mean": round(mean(thresholds), 6),
                    "final_at_floor": sum(v <= 0.840001 for v in thresholds),
                }
            )

    for r in records:
        if r["arm"] != "normal":
            continue
        row = {"seed": r["seed"], "family": r["family"]}
        for rule, phase in product(NORMAL_RULES, PHASES):
            group = phase_data(r, rule, phase)
            row[f"{rule}_{phase}"] = complete(group)
        old = phase_data(r, "disabled", "after")
        new = phase_data(r, "local", "after")
        assert_that(
            [(p["spec"], p["expected"]) for p in old] == [(p["spec"], p["expected"]) for p in new],
            "Unpaired recall probes",
        )
        row["new_wrong"] = sum(wrong(n) and not wrong(o) for o, n in zip(old, new, strict=True))
        pairs.append(row)

    paired = []
    for control, phase in product(COMPARISONS, ("after", "retained")):
        contrasts = [
            (r[f"local_{phase}"], r[f"{control}_{phase}"])
            for r in pairs
        ]
        effect = interval(crossed(pairs, lambda r: r[f"local_{phase}"] - r[f"{control}_{phase}"]))
        paired.append(
            {
                "control": control,
                "phase": phase,
                "gains": sum(a > b for a, b in contrasts),
                "losses": sum(a < b for a, b in contrasts),
                "effect_pp": round(100 * effect[0], 6),
                "lower_pp": round(100 * effect[1], 6),
                "upper_pp": round(100 * effect[2], 6),
            }
        )

    primary = next(r for r in sums if (r["acquisition"], r["rule"], r["phase"]) == ("normal", "local", "after"))
    frozen = next(r for r in sums if (r["acquisition"], r["phase"]) == ("frozen", "after"))
    main = paired[0]
    net_gain = main["gains"] - main["losses"]
    new_wrong = sum(r["new_wrong"] for r in pairs)
    gates = {
        "sessions": len(pairs),
        "local_complete": primary["complete"],
        "net_gain": net_gain,
        "new_wrong": new_wrong,
        "isolated_spikes": primary["isolated_spikes"],
        "frozen_complete": frozen["complete"],
        "retention_losses": sum(r["local_after"] > r["local_retained"] for r in pairs),
        "retention_gains": sum(r["local_after"] < r["local_retained"] for r in pairs),
        "passes": (
            primary["complete"] >= 12
            and net_gain >= 6
            and frozen["complete"] <= 1
            and not new_wrong
            and not primary["isolated_spikes"]
        ),
    }
    return {"summary.csv": sums, "pairs.csv": pairs, "contrasts.csv": paired}, gates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    command = parser.parse_args().command
    saved = OUT / "observations.json.gz"
    if command == "run":
        assert_that(not saved.exists(), "Use a fresh result target")
        OUT.mkdir(exist_ok=True)
    else:
        archive = runner.load(saved)
        for path, digest in archive["sources"].items():
            assert_that(checksum(LAB / path) == digest, f"Source changed {path}")
    if command == "verify":
        records = archive["records"]
    else:
        binary = checksum(BINARY)
        with ThreadPoolExecutor(max_workers=6) as pool:
            records = list(pool.map(measure, design()))
        assert_that(checksum(BINARY) == binary, "Native runtime changed")
        if command == "replay":
            assert_that(records == archive["records"], "Native confirmation replay differs")
    tables, gates = report(records)
    if command == "run":
        paths = (
            HERE / "CONFIRM.md",
            Path(__file__),
            HERE / "Cargo.toml",
            HERE / "Cargo.lock",
            HERE / "build.rs",
            HERE / "src/main.rs",
            HERE / "src/confirm.rs",
            HERE.parent / "study.py",
            HERE.parent / "src/local.rs",
            LAB / "examples/action_effect.rs",
            LAB / "action_effect/study.py",
            LAB / "neural_scaling/fit_models.py",
        )
        runner.save(
            saved,
            {
                "binary": binary,
                "sources": {str(p.relative_to(LAB)): checksum(p) for p in paths},
                "records": records,
            },
        )
        for name, rows in tables.items():
            write(OUT / name, rows)
        runner.save(OUT / "decision.json", gates)
    else:
        assert_that(gates == runner.load(OUT / "decision.json"), "Confirmation gates changed")
        with TemporaryDirectory() as temp:
            for name, rows in tables.items():
                target = Path(temp) / name
                write(target, rows)
                assert_that(target.read_bytes() == (OUT / name).read_bytes(), f"Table changed {name}")
    print(len(records), "native acquisition histories", gates)


if __name__ == "__main__":
    main()
