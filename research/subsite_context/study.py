"""Measure whether physical subsite timings support native context recall."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from native_context.study import LAB, assert_that
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum
from temporal_context.study import BINARY, calls, conjunction, measure, success

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ORIGIN = LAB / "cortex_timing/results/confirm/observations.json.gz"
SEEDS = (90331, 90332)
FAMILIES = (90341, 90342, 90343, 90344)
REGIMES = ("baseline", "delay_lane")
SETTINGS = (("native", 4000, 250), ("native", 24000, 250))


def collect():
    records = runner.load(ORIGIN)["records"]
    index = {(r["seed"], r["family"]): r for r in records}
    inputs = []
    for seed, family in product(SEEDS, FAMILIES):
        row = index[seed, family]
        source = row["result"]
        assert_that(row["cost"]["exit"] == 0, "Cortex run failed")
        assert_that(
            runner.digest(source) == row["sha"], "Published Cortex hash changed"
        )
        assert_that(
            [source["cells"], source["contacts"]] == [880, 9696],
            "Cortex budget changed",
        )
        code, revisions = {}, {}
        for arm in source["arms"]:
            regime = arm["regime"]
            if regime not in REGIMES or arm["weights"] != "initial":
                continue
            revision = arm["revision"]
            assert_that(revision["active"] == 9696, "Active contacts changed")
            assert_that(
                revision["excitation_changed"]
                == revision["inhibitory_weight_changed"]
                == revision["tau_changed"]
                == 0,
                "Unintended Cortex changes",
            )
            assert_that(
                revision["delay_changed"] == (9216 if regime == "delay_lane" else 0),
                "Cortex delays changed",
            )
            revisions[regime] = revision["pairs"]
            code[regime] = {}
            for role in ("references", "probes"):
                assert_that(len(arm[role]) == 4, "Source scenes changed")
                code[regime][role] = [sample["spikes"] for sample in arm[role][:2]]
        assert_that(
            set(code) == set(REGIMES) and len(set(revisions.values())) == 1,
            "Cortex graph changed",
        )
        inputs.append({"seed": seed, "family": family, "sha": row["sha"], "code": code})
    return inputs


def analyze(inputs, records):
    mapping_and_graph, pulse_match, arms = {}, {}, {}
    for r in records:
        seed, family = r["seed"], r["family"]
        source, span, learned = r["source"], r["span"], r["D_plastic"]
        paired = r["ports"], r["graph"]
        assert_that(
            mapping_and_graph.setdefault((seed, family), paired) == paired,
            "Graph or ports changed",
        )
        p = seed, family, source, span
        assert_that(
            pulse_match.setdefault(p, r["pulses"]) == r["pulses"],
            "Pulses changed between frozen and learned",
        )
        arms.setdefault((source, span, learned), []).append(r)

    diagnostics = {}
    summaries, contrasts = [], []
    for (source, span, learned), cohort in arms.items():
        key = source, span
        if key not in diagnostics:
            patterns = [r["code"][source]["probes"] for r in inputs]
            selected = [
                [[event for event in t if event[0] < span] for t in pair]
                for pair in patterns
            ]
            carriers = [[{i for _, i in t} for t in pair] for pair in selected]
            diagnostics[key] = {
                "distinct_replays": sum(a != b for a, b in selected),
                "distinct_carriers": sum(a != b for a, b in carriers),
                "silent_replays": sum(not t for pair in selected for t in pair),
                "sparse_replays": sum(
                    0 < len(s) < 4 for pair in carriers for s in pair
                ),
                "pulse_count": sum(len(t) for pair in selected for t in pair),
            }
        probes = [p for r in cohort for p in calls(r, "after", "visual")]
        summaries.append(
            {
                "Cortex": source,
                "window_us": span,
                "D_plastic": learned,
                "pairs": len(cohort),
                "before_correct": sum(success(r, "visual", "before") for r in cohort),
                "both_correct": sum(success(r, "visual") for r in cohort),
                "conjunction": sum(conjunction(r) for r in cohort),
                "copied_correct": sum(success(r, "duplicated") for r in cohort),
                "isolated_context_abstention": sum(
                    success(r, "context_only") for r in cohort
                ),
                "isolated_cue_abstention": sum(success(r, "cue_only") for r in cohort),
                "blank_abstention": sum(success(r, "blank") for r in cohort),
                "probe_correct": sum(p[3] == p[4] for p in probes),
                "probe_undecided": sum(p[4] < 0 for p in probes),
                "probe_wrong": sum(p[4] >= 0 and p[3] != p[4] for p in probes),
                **diagnostics[key],
            }
        )
        if learned and source == "delay_lane":
            current = crossed(cohort, lambda r: success(r, "visual"))
            for control, ctrl in (
                ("D_frozen", arms[source, span, False]),
                ("C_baseline", arms["baseline", span, True]),
            ):
                delta, low, high = interval(
                    current - crossed(ctrl, lambda r: success(r, "visual"))
                )
                contrasts.append(
                    {
                        "window_us": span,
                        "control": control,
                        "effect": delta,
                        "lower95": low,
                        "upper95": high,
                        "passes": bool(
                            current.mean() >= 0.5 and delta >= 0.25 and low > 0
                        ),
                    }
                )
    return {"summary.csv": summaries, "effects.csv": contrasts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    saved = RESULTS / "observations.json.gz"
    if args.collect:
        assert_that(not saved.exists(), "Use a fresh result target")
        inputs = collect()
    else:
        original = runner.load(saved)
        inputs = original["inputs"]
        assert_that(
            checksum(ORIGIN) == original["source_sha"], "Published Cortex data changed"
        )
        for path, digest in original["sources"].items():
            assert_that(checksum(LAB / path) == digest, f"Source changed {path}")
    assert_that(
        [(x["seed"], x["family"]) for x in inputs] == list(product(SEEDS, FAMILIES)),
        "Cohort differs",
    )
    before = checksum(BINARY)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        records = list(
            pool.map(measure, product(inputs, REGIMES, SETTINGS, (True, False)))
        )
    assert_that(checksum(BINARY) == before, "Native runtime changed")
    summary = analyze(inputs, records)
    if args.collect:
        paths = (
            HERE / "PLAN.md",
            Path(__file__),
            LAB / "temporal_context/study.py",
            LAB / "examples/temporal_context.rs",
            LAB / "examples/cortex_timing.rs",
            LAB / "cortex_timing/native.rs",
        )
        runner.save(
            saved,
            {
                "sources": {str(p.relative_to(LAB)): checksum(p) for p in paths},
                "source_sha": checksum(ORIGIN),
                "D_binary": before,
                "inputs": inputs,
                "records": records,
                "summary": summary,
            },
        )
        for name, rows in summary.items():
            write(RESULTS / name, rows)
    else:
        assert_that(
            original["records"] == records and original["summary"] == summary,
            "Native replay changed",
        )
        for name, rows in summary.items():
            with (RESULTS / name).open(newline="", encoding="utf-8") as file:
                table = csv.DictReader(file)
                actual = list(table)
                assert_that(
                    actual == [{k: str(v) for k, v in r.items()} for r in rows],
                    f"Table changed {name}",
                )
    print(f"Verified {len(records)} Cortex→D histories")


if __name__ == "__main__":
    main()
