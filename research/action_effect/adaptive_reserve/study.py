"""Measure a local threshold adaptation on native, feedback-free action histories."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from action_effect.study import assert_that, choice, request
from ndm0.host import execute
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = HERE / "results"
BINARY = LAB / "target/release/nerva-action-adaptive-reserve"
SEEDS = range(91401, 91405)
FAMILIES = range(91461, 91464)
ARMS = ("normal", "frozen")
RULES = ("fixed1", "fixed084", "local", "faster", "disabled")
PHASES = ("before", "after", "retained")


def design():
    return list(product(SEEDS, FAMILIES, ARMS))


def probes(rows):
    outcome = []
    for r in rows:
        mode = r["mode"]
        spec = (r["mode"], r["context"], r["motor"])
        result = r["result"]
        assert_that(not result["feedback"] and not result["changes"], "Probe learned")
        assert_that(result["executed"] == r["motor"], "Probe action failed")
        normal = mode == "normal" and r["motor"] is not None
        expected = result["effect"][0] if normal else -1
        outcome.append(
            {
                "spec": list(spec),
                "expected": expected,
                "choice": choice(result["predicted_counts"]),
                "counts": result["predicted_counts"],
                "isolated_spikes": 0 if normal else len(result["senses"]),
            }
        )
    return outcome


def measure(case):
    seed, family, arm = case
    job = request(seed, family, True, arm)
    native, cost = execute(job, 120, BINARY)
    assert_that(native is not None, f"Native adaptation failed {case}: {cost}")
    assert_that([native["cells"], len(native["edges"])] == [208, 5648], "Graph changed")
    assert_that(
        len(native["acquisition"]) == len(job["exposure"]),
        "Physical acquisition missing",
    )
    assert_that(
        all(r["feedback"] for r in native["acquisition"]),
        "Physical acquisition omitted feedback",
    )
    arms = {r["rule"]: r["result"] for r in native["arms"]}
    assert_that(tuple(arms) == RULES, "Incomplete rule set")
    assert_that(
        arms["fixed1"] == arms["disabled"], "Disabled regulation changed traces"
    )
    before = probes(native["untrained"])
    summary = {}
    for rule, r in arms.items():
        history = r["history"]
        assert_that(len(history) == len(job["exposure"]), "Missing adaptation practice")
        assert_that(
            all(not x["feedback"] and not x["changes"] for x in history),
            "Adaptation received feedback or synaptic learning",
        )
        assert_that(
            all(
                a["executed"] == b["executed"] and a["effect"] == b["effect"]
                for a, b in zip(history, arms["fixed1"]["history"], strict=True)
            ),
            "Physical action affected by the regulation arm",
        )
        for field in ("thresholds", "retained_thresholds"):
            assert_that(
                len(r[field]) == 32
                and all(0.839999 <= x <= 1.040001 for x in r[field]),
                "Threshold outside bounds",
            )
        summary[rule] = {
            "probes": {p: probes(r[p]) for p in PHASES},
            "thresholds": r["thresholds"],
            "retained_thresholds": r["retained_thresholds"],
            "updates": sum(x["adjusted"] for x in history),
            "adequate": sum(x["adequate"] for x in history),
            "idle_updates": sum(q[0] for q in r["idle"]),
        }
    return {
        "seed": seed,
        "family": family,
        "arm": arm,
        "graph": runner.digest(native["edges"]),
        "request": runner.digest(job),
        "native": runner.digest(native),
        "untrained": before,
        "arms": summary,
    }


def complete(group):
    assert_that(
        sum(p["expected"] >= 0 for p in group) == 4, "Missing contextual probes"
    )
    return int(
        all(p["choice"] == p["expected"] and not p["isolated_spikes"] for p in group)
    )


def report(records):
    assert_that(
        [(x["seed"], x["family"], x["arm"]) for x in records] == design(),
        "Cohort mismatch",
    )
    graphs = {}
    for r in records:
        seed, graph = r["seed"], r["graph"]
        assert_that(
            graphs.setdefault(seed, graph) == graph, "Graph changed across arms"
        )
    sums, paired = [], []
    for arm, rule, phase in product(ARMS, RULES, PHASES):
        cohort = [r for r in records if r["arm"] == arm]
        stores = [r["arms"][rule] for r in cohort]
        sets = [r["probes"][phase] for r in stores]
        attempts = [p for group in sets for p in group if p["expected"] >= 0]
        field = "retained_thresholds" if phase == "retained" else "thresholds"
        values = [t for r in stores for t in r[field]]
        sums.append(
            {
                "arm": arm,
                "rule": rule,
                "phase": phase,
                "sessions": len(sets),
                "complete": sum(complete(group) for group in sets),
                "correct": sum(p["choice"] == p["expected"] for p in attempts),
                "wrong": sum(0 <= p["choice"] != p["expected"] for p in attempts),
                "silent": sum(not any(p["counts"]) for p in attempts),
                "isolated_spikes": sum(
                    p["isolated_spikes"] for group in sets for p in group
                ),
                "final_threshold_mean": round(mean(values), 6),
                "final_threshold_min": round(min(values), 6),
                "final_threshold_max": round(max(values), 6),
                "final_at_floor": sum(x <= 0.840001 for x in values),
                "local_updates": sum(r["updates"] for r in stores),
                "quiet_updates": sum(r["idle_updates"] for r in stores),
            }
        )
    for r in records:
        if r["arm"] != "normal":
            continue
        fixed = r["arms"]["fixed1"]["probes"]["after"]
        local = r["arms"]["local"]["probes"]["after"]
        assert_that(
            [p["spec"] for p in fixed] == [p["spec"] for p in local],
            "Unpaired recall probes",
        )
        wrong = sum(
            new["choice"] >= 0
            and new["choice"] != new["expected"]
            and (old["choice"] < 0 or old["choice"] == old["expected"])
            for old, new in zip(fixed, local, strict=True)
            if new["expected"] >= 0
        )
        paired.append(
            {
                "seed": r["seed"],
                "family": r["family"],
                "fixed1": complete(fixed),
                "local": complete(local),
                "retained_local": complete(r["arms"]["local"]["probes"]["retained"]),
                "new_wrong": wrong,
            }
        )
    records_by = {(r["arm"], r["rule"], r["phase"]): r for r in sums}
    fixed = records_by["normal", "fixed1", "after"]
    primary = records_by["normal", "local", "after"]
    pre_frozen = records_by["frozen", "local", "after"]["complete"]
    retained = records_by["normal", "local", "retained"]["complete"]
    gain = primary["complete"] - fixed["complete"]
    new_wrong = sum(r["new_wrong"] for r in paired)
    effect = interval(crossed(paired, lambda r: r["local"] - r["fixed1"]))
    gates = {
        "sessions": primary["sessions"],
        "complete": primary["complete"],
        "fixed1_complete": fixed["complete"],
        "gain": gain,
        "gain_ci95_pp": [round(100 * x, 6) for x in effect],
        "retained": retained,
        "retention_losses": sum(r["local"] and not r["retained_local"] for r in paired),
        "frozen": pre_frozen,
        "new_wrong": new_wrong,
        "isolated_spikes": primary["isolated_spikes"],
        "passed": (
            primary["complete"] >= 6
            and gain >= 3
            and pre_frozen <= 1
            and new_wrong == 0
            and primary["isolated_spikes"] == 0
        ),
    }
    return {"summary.csv": sums, "pairs.csv": paired}, gates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    args = parser.parse_args()
    saved = OUT / "observations.json.gz"
    if args.command == "run":
        assert_that(not saved.exists(), "Use a fresh result target")
    else:
        archive = runner.load(saved)
        for path, digest in archive["sources"].items():
            assert_that(checksum(LAB / path) == digest, f"Source changed {path}")
    if args.command == "verify":
        records = archive["records"]
    else:
        binary = checksum(BINARY)
        with ThreadPoolExecutor(max_workers=6) as pool:
            records = list(pool.map(measure, design()))
        assert_that(checksum(BINARY) == binary, "Native runtime changed")
        if args.command == "replay":
            assert_that(
                records == archive["records"], "Native adaptation replay differs"
            )
    tables, gates = report(records)
    if args.command == "run":
        paths = (
            HERE / "PLAN.md",
            Path(__file__),
            HERE / "Cargo.toml",
            HERE / "Cargo.lock",
            HERE / "build.rs",
            HERE / "src/main.rs",
            HERE / "src/local.rs",
            LAB / "examples/action_effect.rs",
            LAB / "action_effect/study.py",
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
        runner.save(OUT / "decision.json", gates)
    else:
        assert_that(
            gates == runner.load(OUT / "decision.json"), "Adaptation gate changed"
        )
        with TemporaryDirectory() as temp:
            for name, rows in tables.items():
                target = Path(temp) / name
                write(target, rows)
                assert_that(
                    target.read_bytes() == (OUT / name).read_bytes(),
                    f"Table changed {name}",
                )
    print(len(records), "independent paired native acquisition histories", gates)


if __name__ == "__main__":
    main()
