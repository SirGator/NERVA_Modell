"""Relay spikes of the native C ensemble to fixed ports of the native D graph."""

import argparse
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
SEEDS = (91011, 91012)
FAMILIES = tuple(range(90911, 90916))
SOURCE_ARMS = ("competition", "frozen")
OFFSET_US = 13_900
CUTOFF_US = 3_250
SOURCE_BUDGET = [1276, 12792]
TARGET_BUDGET = [CELLS, CELLS * DEGREE]


def collect(path):
    manifest = runner.load(path / "manifest.json.gz")
    dose = manifest["decision"]["dose"]
    observations = []
    for seed, family in product(SEEDS, FAMILIES):
        source = runner.load(path / f"raster-{seed}-{family}-{dose}.json.gz")
        native = source["result"]
        assert_that(
            runner.digest(native) == source["sha"], "C-native result hash changed"
        )
        assert_that(
            [native["cells"], native["contacts"]] == SOURCE_BUDGET, "C budget changed"
        )
        arms = {}
        for arm in native["arms"]:
            if arm["name"] not in SOURCE_ARMS:
                continue
            assert_that(
                arm["active_contacts"] == SOURCE_BUDGET[1], "C active edges changed"
            )
            quiet = [x for x in arm["conditions"] if x["crowded"] is False]
            assert_that(len(quiet) == 1, "Missing quiet condition")
            arm_frames = {}
            for role in ("references", "probes"):
                arm_frames[role] = [
                    [spike for spike in scene["ensemble"] if 0 <= spike[0] < CUTOFF_US]
                    for scene in quiet[0][role][:2]
                ]
            arms[arm["name"]] = arm_frames
        assert_that(set(arms) == set(SOURCE_ARMS), "Missing C conditions")
        observations.append(
            {
                "seed": seed,
                "family": family,
                "dose": source["dose"],
                "source_hash": source["sha"],
                "source_budget": SOURCE_BUDGET,
                "images": source["images"],
                "spikes": arms,
            }
        )
    return observations


def request(source, arm, learned):
    seed, family = source["seed"], source["family"]
    rng = Random(64_001 + seed * 1013 + family)
    indices = rng.sample(range(CELLS), CELLS)
    ports = indices[:24]
    cue = indices[24:32]
    outputs = [indices[32:48], indices[48:64]]
    mapping = rng.sample(range(2), 2)
    frames = []
    checks = []

    def translate(trace, bin_us):
        assert_that(
            all(0 <= t < CUTOFF_US and 0 <= i < len(ports) for t, i in trace),
            "Invalid C spikes",
        )
        return [(OFFSET_US + t // bin_us * bin_us, ports[i]) for t, i in trace]

    def insert(trace, with_cue, target=(), probe=False, bin_us=1):
        schedule = translate(trace, bin_us)
        if with_cue:
            schedule.extend((CUE_US, j) for j in cue)
        schedule.extend((TARGET_US, j) for j in target)
        frames.append({"pulses": sorted(schedule), "probe": probe, "cut": []})

    def test(phase):
        probes = source["spikes"][arm]["probes"]
        for mode, i in product(("visual", "same_trace", "rounded"), range(2)):
            checks.append((len(frames), phase, mode, i, mapping[i]))
            chosen = 0 if mode == "same_trace" else i
            insert(
                probes[chosen], True, probe=True, bin_us=500 if mode == "rounded" else 1
            )
        for mode, with_cue in (("cue_only", True), ("empty", False)):
            checks.append((len(frames), phase, mode, -1, -1))
            insert([], with_cue, probe=True)

    test("before")
    refs = source["spikes"][arm]["references"]
    for _ in range(12):
        for i in rng.sample(range(2), 2):
            insert(refs[i], True, target=outputs[mapping[i]])
    test("after")
    return (
        {"seed": 900101 + seed - SEEDS[0], "plastic": learned, "frames": frames},
        checks,
        outputs,
        runner.digest([ports, cue, outputs]),
    )


def measure(spec):
    source, arm, learned = spec
    seed, family = source["seed"], source["family"]
    job, checks, outputs, mapping = request(source, arm, learned)
    native, cost = execute(job, LIMIT, BIN)
    assert_that(native is not None, f"C→D native failure {cost}")
    contacts = native["src"]
    assert_that(len(contacts) == TARGET_BUDGET[1], "D contact count changed")
    assert_that(all(0 <= j < CELLS for j in contacts), "D source count changed")
    assert_that(
        all(r["muted"] == 0 for r in native["events"]), "D edge enabled status changed"
    )
    assert_that(learned or not native["changed"], "D frozen weights changed")
    data = {}
    for frame, phase, mode, i, expected in checks:
        item = native["events"][frame]
        assert_that(item["changes"] == 0, "Probe learned")
        counts, pick = response(item["spikes"], outputs)
        data.setdefault(phase, {}).setdefault(mode, []).append(
            {
                "context": i,
                "expected": expected,
                "counts": counts,
                "choice": pick,
                "correct": pick == expected,
            }
        )

    for p in data.values():
        assert_that(
            p["same_trace"][0]["counts"] == p["same_trace"][1]["counts"],
            "Identical context replay gave unequal answers",
        )
    return {
        "seed": seed,
        "family": family,
        "arm": arm,
        "learned": learned,
        "outputs": data,
        "mapping": mapping,
        "wiring": runner.digest([contacts, native["inh"]]),
        "native_hash": runner.digest(native),
        "request_hash": runner.digest(job),
        "target_budget": TARGET_BUDGET,
    }


def summarize(inputs, records):
    mapping_and_graph = {}
    for r in records:
        k = r["seed"], r["family"]
        paired = (r["mapping"], r["wiring"])
        assert_that(
            mapping_and_graph.setdefault(k, paired) == paired, "Port or graph changed"
        )

    rows = []
    for arm, learned in product(SOURCE_ARMS, (True, False)):
        r = [x for x in records if x["arm"] == arm and x["learned"] == learned]
        before = [x["outputs"]["before"] for x in r]
        after = [x["outputs"]["after"] for x in r]
        original = [x["spikes"][arm] for x in inputs]
        rows.append(
            {
                "C": arm,
                "D_learned": learned,
                "pairs": len(r),
                "before_correct": sum(
                    all(z["correct"] for z in p["visual"]) for p in before
                ),
                "after_correct": sum(
                    all(z["correct"] for z in p["visual"]) for p in after
                ),
                "after_rounded_correct": sum(
                    all(z["correct"] for z in p["rounded"]) for p in after
                ),
                "identical_control_correct": sum(
                    all(z["correct"] for z in p["same_trace"]) for p in after
                ),
                "cue_abstention": sum(p["cue_only"][0]["correct"] for p in after),
                "empty_abstention": sum(p["empty"][0]["correct"] for p in after),
                "distinct_test_traces": sum(
                    a["probes"][0] != a["probes"][1] for a in original
                ),
                "distinct_test_sets": sum(
                    {i for _, i in a["probes"][0]} != {i for _, i in a["probes"][1]}
                    for a in original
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
        assert_that(not saved.exists(), "Initial archive already exists")
        inputs = collect(args.collect)
    else:
        original = runner.load(saved)
        inputs = original["inputs"]
    keys = [(x["seed"], x["family"]) for x in inputs]
    assert_that(keys == list(product(SEEDS, FAMILIES)), "Unexpected input cohort")
    full = [
        (x, arm, learned)
        for x, arm, learned in product(inputs, SOURCE_ARMS, (True, False))
    ]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        records = list(pool.map(measure, full))
    rows = summarize(inputs, records)
    if args.collect:
        paths = (
            HERE / "PLAN.md",
            Path(__file__),
            LAB / "examples/link_learning.rs",
            LAB / "examples/ensemble_specialization.rs",
            LAB / "ensemble_specialization/tissue.rs",
            LAB / "native_context/schedule.py",
        )
        runner.save(
            saved,
            {
                "inputs": inputs,
                "native_sha": checksum(BIN),
                "sources": {str(p.relative_to(LAB)): checksum(p) for p in paths},
                "records": records,
                "summary": rows,
            },
        )
        write(RESULTS / "summary.csv", rows)
    else:
        for path, digest in original["sources"].items():
            assert_that(checksum(LAB / path) == digest, f"Source changed {path}")
        assert_that(
            original["records"] == records and original["summary"] == rows,
            "Replay changed",
        )
    print(f"Verified {len(records)} native D histories")


if __name__ == "__main__":
    main()
