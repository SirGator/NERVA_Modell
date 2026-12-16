"""Diagnose early E/F Cortex spikes in the native D graph."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from native_context.schedule import CUE_US, TARGET_US, response
from native_context.study import BIN, CELLS, DEGREE, LAB, LIMIT, assert_that
from ndm0.host import execute
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
SEEDS = (90221, 90222)
FAMILIES = tuple(range(90231, 90235))
SOURCES = {"E": "fine", "F": "stream"}
CORTEX_ARMS = ("frozen", "plastic")
D_BUDGET = [CELLS, CELLS * DEGREE]
C_BUDGET = [880, 9696]
PORTS = 96
OFFSET_US = 13_000
CUTOFF_US = 4_000


def collect(folder):
    archive = []
    for seed, family in product(SEEDS, FAMILIES):
        paired = {}
        for shape, prefix in SOURCES.items():
            source = runner.load(folder / f"{prefix}-{seed}-{family}-210.json.gz")
            native = source["result"]
            assert_that(
                runner.digest(native) == source["sha"], "Cortex-native hash differs"
            )
            assert_that(source["cost"]["exit"] == 0, "Cortex history failed")
            chosen = [
                x for x in native["configurations"] if x["shape"]["name"] == shape
            ]
            assert_that(
                len(chosen) == 1 and chosen[0]["shape"]["cells"] == PORTS,
                "Wrong cortex",
            )
            frontend = native["frontend"]
            front_hash = runner.digest([frontend["references"], frontend["probes"]])
            arms = {}
            for arm in chosen[0]["arms"]:
                inv = arm["inventory"]
                assert_that(
                    [inv["cells"], inv["contacts"]] == C_BUDGET, "Cortex budget differs"
                )
                roles = {}
                for role in ("references", "probes"):
                    assert_that(len(arm[role]) == 4, "Expected four source scenes")
                    roles[role] = [
                        {
                            "full_spikes": len(trace),
                            "early": [
                                entry for entry in trace if 0 <= entry[0] < CUTOFF_US
                            ],
                        }
                        for trace in arm[role][:2]
                    ]
                arms[arm["name"]] = {"wiring": inv["wiring"], "traces": roles}
            assert_that(set(arms) == set(CORTEX_ARMS), "Cortex arm missing")
            paired[shape] = {"native": source["sha"], "front": front_hash, "arms": arms}
        left, right = paired["E"], paired["F"]
        assert_that(left["front"] == right["front"], "E/F probe afferents differ")
        same_graph = {
            entry["wiring"] for s in paired.values() for entry in s["arms"].values()
        }
        assert_that(len(same_graph) == 1, "E/F cortex graph differs")
        assert_that(
            left["arms"]["frozen"] == right["arms"]["frozen"], "E/F frozen codes differ"
        )
        archive.append({"seed": seed, "family": family, "sources": paired})
    return archive


def request(source, shape, cortex, learned):
    seed, family = source["seed"], source["family"]
    rng = Random(seed * 1013 + family + 90297)
    sites = rng.sample(range(CELLS), CELLS)
    ports = sites[:PORTS]
    cue = sites[PORTS : PORTS + 8]
    outputs = [sites[104:120], sites[120:136]]
    mapping = rng.sample(range(2), 2)
    patterns = source["sources"][shape]["arms"][cortex]["traces"]
    frames = []
    probes = []

    def frame(ctx, include_cue, target=(), probe=False):
        assert_that(
            all(0 <= t < CUTOFF_US and 0 <= i < PORTS for t, i in ctx),
            "Invalid input spike",
        )
        events = [(OFFSET_US + t, ports[i]) for t, i in ctx]
        if include_cue:
            events.extend((CUE_US, i) for i in cue)
        events.extend((TARGET_US, i) for i in target)
        frames.append({"pulses": sorted(events), "probe": probe, "cut": []})

    def test(phase):
        for mode, i in product(("visual", "duplicated", "context_only"), range(2)):
            probes.append(
                (
                    len(frames),
                    phase,
                    mode,
                    i,
                    -1 if mode == "context_only" else mapping[i],
                )
            )
            src = 0 if mode == "duplicated" else i
            frame(patterns["probes"][src]["early"], mode != "context_only", probe=True)
        for mode, cued in (("cue_only", True), ("blank", False)):
            probes.append((len(frames), phase, mode, -1, -1))
            frame([], cued, probe=True)

    test("before")
    for _ in range(12):
        for i in rng.sample(range(2), 2):
            frame(patterns["references"][i]["early"], True, target=outputs[mapping[i]])
    test("after")
    return (
        {"seed": seed + 6000, "plastic": learned, "frames": frames},
        probes,
        outputs,
        runner.digest([ports, cue, outputs]),
    )


def measure(spec):
    source, shape, cortex, learned = spec
    seed, family = source["seed"], source["family"]
    job, probes, outputs, ports = request(*spec)
    native, cost = execute(job, LIMIT, BIN)
    assert_that(native is not None, f"D native failure {cost}")
    contacts = native["src"]
    assert_that(
        len(contacts) == D_BUDGET[1] and set(contacts) == set(range(CELLS)),
        "D budget differs",
    )
    assert_that(all(r["muted"] == 0 for r in native["events"]), "D contacts differ")
    assert_that(learned or not native["changed"], "D frozen weights changed")
    observations = []
    for frame, phase, mode, context, expected in probes:
        observed = native["events"][frame]
        assert_that(observed["changes"] == 0, "Probe learned")
        counts, pick = response(observed["spikes"], outputs)
        observations.append([phase, mode, context, expected, pick, *counts])
    for phase in ("before", "after"):
        a, b = [v for v in observations if tuple(v[:2]) == (phase, "duplicated")]
        assert_that(a[4:] == b[4:], "Copied trace changed native response")
    return {
        "seed": seed,
        "family": family,
        "shape": shape,
        "cortex": cortex,
        "D_plastic": learned,
        "D_budget": D_BUDGET,
        "graph": runner.digest([contacts, native["inh"]]),
        "ports": ports,
        "request": runner.digest(job),
        "native": runner.digest(native),
        "probes": observations,
    }


def calls(r, phase, mode):
    return [x for x in r["probes"] if tuple(x[:2]) == (phase, mode)]


def successes(cohort, mode, phase="after"):
    return sum(all(q[3] == q[4] for q in calls(r, phase, mode)) for r in cohort)


def summarize(inputs, records):
    mapping_and_graph = {}
    for r in records:
        key = r["seed"], r["family"]
        paired = r["ports"], r["graph"]
        assert_that(
            mapping_and_graph.setdefault(key, paired) == paired,
            "Graph or ports changed",
        )
    rows = []
    for shape, cortex, learned in product(SOURCES, CORTEX_ARMS, (True, False)):
        cohort = [
            r
            for r in records
            if (r["shape"], r["cortex"], r["D_plastic"]) == (shape, cortex, learned)
        ]
        patterns = [x["sources"][shape]["arms"][cortex]["traces"] for x in inputs]
        probes = [[r["early"] for r in pair["probes"]] for pair in patterns]
        carriers = [[{i for _, i in x} for x in pair] for pair in probes]

        individual = [x for r in cohort for x in calls(r, "after", "visual")]
        rows.append(
            {
                "shape": shape,
                "cortex": cortex,
                "D_plastic": learned,
                "cases": len(cohort),
                "before_correct": successes(cohort, "visual", "before"),
                "after_correct": successes(cohort, "visual"),
                "copied_correct": successes(cohort, "duplicated"),
                "context_only_abstention": successes(cohort, "context_only"),
                "cue_only_abstention": successes(cohort, "cue_only"),
                "blank_abstention": successes(cohort, "blank"),
                "probe_correct": sum(p[3] == p[4] for p in individual),
                "probe_undecided": sum(p[4] < 0 for p in individual),
                "probe_wrong": sum(p[4] >= 0 and p[3] != p[4] for p in individual),
                "distinct_traces": sum(a != b for a, b in probes),
                "distinct_carriers": sum(a != b for a, b in carriers),
                "silent_traces": sum(not x for pair in probes for x in pair),
                "sparse_carriers": sum(
                    0 < len(x) < 4 for pair in carriers for x in pair
                ),
                "kept_spikes": sum(len(x) for pair in probes for x in pair),
                "full_spikes": sum(
                    r["full_spikes"] for p in patterns for r in p["probes"]
                ),
            }
        )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    saved = RESULTS / "observations.json.gz"
    if args.collect:
        assert_that(not saved.exists(), "Use a fresh result target")
        inputs = collect(args.collect)
    else:
        original = runner.load(saved)
        inputs = original["inputs"]
    assert_that(
        [(x["seed"], x["family"]) for x in inputs] == list(product(SEEDS, FAMILIES)),
        "Cohort differs",
    )
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        records = list(
            pool.map(measure, product(inputs, SOURCES, CORTEX_ARMS, (True, False)))
        )
    summary = summarize(inputs, records)
    if args.collect:
        sources = (
            HERE / "PLAN.md",
            Path(__file__),
            LAB / "examples/representation_capacity.rs",
            LAB / "representation_capacity/native.rs",
            LAB / "examples/link_learning.rs",
            LAB / "native_context/schedule.py",
        )
        runner.save(
            saved,
            {
                "inputs": inputs,
                "sources": {str(p.relative_to(LAB)): checksum(p) for p in sources},
                "D_binary": checksum(BIN),
                "records": records,
                "summary": summary,
            },
        )
        write(RESULTS / "summary.csv", summary)
    else:
        for path, digest in original["sources"].items():
            assert_that(checksum(LAB / path) == digest, f"Source changed {path}")
        assert_that(
            original["records"] == records and original["summary"] == summary,
            "Replay differs",
        )
        with (RESULTS / "summary.csv").open(newline="", encoding="utf-8") as file:
            table = csv.DictReader(file)
            actual = list(table)
            assert_that(
                actual == [{k: str(v) for k, v in r.items()} for r in summary],
                "Summary differs",
            )
    print(f"Verified {len(records)} Cortex→D histories")


if __name__ == "__main__":
    main()
