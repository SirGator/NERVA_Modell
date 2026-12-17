"""Audit native relative-time relays and context/cue conjunction on visual spikes."""

import argparse
import csv
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from native_context.schedule import CUE_US as ORIGINAL_CUE_US
from native_context.schedule import response
from native_context.study import LAB, assert_that
from ndm0.host import execute
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ORIGIN = LAB / "cortex_timing/results/confirm/observations.json.gz"
BINARY = LAB / "target/release/examples/timed_conjunction"
SEEDS = {"screen": range(90331, 90333), "confirm": range(90333, 90337)}
FAMILIES = range(90341, 90345)
SETTINGS = tuple(product((120, 360), (False, True)))
SOURCES = ("baseline", "delay_lane")
RELAYS = range(104, 224)
OUTPUTS = range(224, 256)
BUDGET = [256, 6016]
CUE_US = 33000
TARGET_US = 34600
CONTEXT_US = 28750
CORTEX_WINDOW = 4000


def collect(stage):
    index = {(r["seed"], r["family"]): r for r in runner.load(ORIGIN)["records"]}
    out = []
    for seed, family in product(SEEDS[stage], FAMILIES):
        row = index[seed, family]
        native = row["result"]
        assert_that(
            row["cost"]["exit"] == 0 and runner.digest(native) == row["sha"],
            "Cortex source changed",
        )
        code, pairs = {}, {}
        for arm in native["arms"]:
            shape = arm["regime"]
            if arm["weights"] != "initial" or shape not in SOURCES:
                continue
            pairs[shape] = arm["revision"]["pairs"]
            code[shape] = {
                role: [v["spikes"] for v in arm[role][:2]]
                for role in ("references", "probes")
            }
        assert_that(
            set(code) == set(SOURCES) and len(set(pairs.values())) == 1,
            "Cortex graphs differ",
        )
        out.append({"seed": seed, "family": family, "sha": row["sha"], "code": code})
    return out


def request(inputs, source, setting, learned):
    seed, family = inputs["seed"], inputs["family"]
    tau, spread = setting
    rng = Random(family + 91217 + seed * 1013)
    ports = rng.sample(range(96), 96)
    group = rng.sample(OUTPUTS, 32)
    outputs = [group[:16], group[16:]]
    mapping = rng.sample(range(2), 2)
    patterns = inputs["code"][source]
    frames, checks = [], []

    def frame(ctx, include_cue, target=(), probe=False):
        assert_that(
            all(0 <= t < 30000 and 0 <= i < 96 for t, i in ctx),
            "Malformed Cortex trace",
        )
        pulses = [(CONTEXT_US + t, ports[i]) for t, i in ctx if t < CORTEX_WINDOW]
        if include_cue:
            pulses.extend((CUE_US, p) for p in range(96, 104))
        pulses.extend((TARGET_US, p) for p in target)
        frames.append({"pulses": sorted(pulses), "probe": probe})

    def test(phase):
        for mode, i in product(("visual", "duplicated", "context_only"), range(2)):
            checks.append(
                (
                    len(frames),
                    phase,
                    mode,
                    i,
                    -1 if mode == "context_only" else mapping[i],
                )
            )
            src = 0 if mode == "duplicated" else i
            frame(patterns["probes"][src], mode != "context_only", probe=True)
        for mode, with_cue in (("cue_only", True), ("blank", False)):
            checks.append((len(frames), phase, mode, -1, -1))
            frame([], with_cue, probe=True)

    test("before")
    for _ in range(16):
        for i in rng.sample(range(2), 2):
            frame(patterns["references"][i], True, target=outputs[mapping[i]])
    for _ in range(12):
        frame([], False)
    test("after")
    job = {
        "seed": seed + 7000,
        "setting": {"tau_us": tau, "spread": spread},
        "plastic": learned,
        "frames": frames,
    }
    return job, checks, outputs, runner.digest([ports, outputs])


def measure(spec):
    inputs, source, setting, learned = spec
    seed, family = inputs["seed"], inputs["family"]
    tau, spread = setting
    job, checks, outputs, port_hash = request(*spec)
    native, cost = execute(job, 90, BINARY)
    assert_that(native is not None, f"Native history failed {spec[1:]} {cost}")
    contacts = native["edges"]
    assert_that([native["cells"], len(contacts)] == BUDGET, "Graph budget changed")
    assert_that(
        native["frame_us"] == 48_000 and len(native["spikes"]) == len(job["frames"]),
        "Frame changed",
    )
    assert_that(
        0.94 <= native["max_context_mass"] < 1.0, "Synaptic context budget changed"
    )
    assert_that(
        learned or all(r["changes"] == 0 for r in native["spikes"]), "Frozen D changed"
    )
    observations = []
    for index, phase, mode, ctx, expected in checks:
        observed = native["spikes"][index]
        assert_that(observed["changes"] == 0, "Probe learned")
        reply = [(t - CUE_US + ORIGINAL_CUE_US, i) for t, i in observed["spikes"]]
        counts, pick = response(reply, outputs)
        spikes = observed["spikes"]
        relay = [[t, i] for t, i in spikes if i in RELAYS]
        assert_that(
            all(n <= 1 for n in Counter(i for _, i in relay).values()),
            "Relay refractory bound failed",
        )
        emitted = sum(i in OUTPUTS for _, i in spikes)
        observations.append(
            {
                "phase": phase,
                "mode": mode,
                "context": ctx,
                "expected": expected,
                "choice": pick,
                "counts": counts,
                "relay": relay,
                "output_spikes": emitted,
            }
        )
    for phase in ("before", "after"):
        a, b = [
            v for v in observations if v["phase"] == phase and v["mode"] == "duplicated"
        ]
        fields = ("choice", "counts", "relay", "output_spikes")
        assert_that(
            all(a[k] == b[k] for k in fields), "Identical contexts changed D response"
        )
    return {
        "seed": seed,
        "family": family,
        "source": source,
        "tau": tau,
        "spread": spread,
        "learned": learned,
        "budget": BUDGET,
        "graph": runner.digest(contacts),
        "ports": port_hash,
        "pulses": runner.digest(job["frames"]),
        "native": runner.digest(native),
        "max_context_mass": native["max_context_mass"],
        "probes": observations,
    }


def calls(row, mode, phase="after"):
    return [p for p in row["probes"] if (p["phase"], p["mode"]) == (phase, mode)]


def success(row, mode, phase="after"):
    cases = calls(row, mode, phase)
    assert_that(
        len(cases) == (1 if mode in ("cue_only", "blank") else 2), "Missing probe"
    )
    return int(all(c["choice"] == c["expected"] for c in cases))


def conjunction(row):
    return int(
        all(success(row, m) for m in ("visual", "context_only", "cue_only", "blank"))
    )


def analyze(inputs, records):
    mapping_and_graph, pulse_match, arms = {}, {}, {}
    for r in records:
        seed, family = r["seed"], r["family"]
        source, tau, spread, learned = [
            r[k] for k in ("source", "tau", "spread", "learned")
        ]
        key = seed, family
        pair = r["ports"], r["graph"]
        assert_that(
            mapping_and_graph.setdefault(key, pair) == pair, "Graph or ports changed"
        )
        assert_that(
            pulse_match.setdefault((*key, source), r["pulses"]) == r["pulses"],
            "Physical pulses changed across D conditions",
        )
        arms.setdefault((source, tau, spread, learned), []).append(r)

    diagnostics = {}
    rows, effects = [], []
    for (source, tau, spread, learned), cohort in arms.items():
        if source not in diagnostics:
            patterns = [r["code"][source]["probes"] for r in inputs]
            vis = [
                [[x for x in t if x[0] < CORTEX_WINDOW] for t in pair]
                for pair in patterns
            ]
            diagnostics[source] = {
                "distinct_replays": sum(a != b for a, b in vis),
                "pulse_count": sum(len(t) for pair in vis for t in pair),
            }
        atoms = [p for r in cohort for p in calls(r, "visual")]
        relays = [[p["relay"] for p in calls(r, "visual")] for r in cohort]
        label = {"source": source, "tau_us": tau, "spread": spread, "learned": learned}
        rows.append(
            {
                **label,
                "pairs": len(cohort),
                "before_correct": sum(success(r, "visual", "before") for r in cohort),
                "both_correct": sum(success(r, "visual") for r in cohort),
                "conjunction": sum(conjunction(r) for r in cohort),
                "copied_correct": sum(success(r, "duplicated") for r in cohort),
                "isolated_output_spikes": sum(
                    p["output_spikes"]
                    for r in cohort
                    for mode in ("context_only", "cue_only", "blank")
                    for p in calls(r, mode)
                ),
                "probe_correct": sum(p["choice"] == p["expected"] for p in atoms),
                "probe_undecided": sum(p["choice"] < 0 for p in atoms),
                "probe_wrong": sum(
                    p["choice"] >= 0 and p["choice"] != p["expected"] for p in atoms
                ),
                "distinct_relay_traces": sum(a != b for a, b in relays),
                "distinct_relay_carriers": sum(
                    {i for _, i in a} != {i for _, i in b} for a, b in relays
                ),
                "empty_relay_traces": sum(not t for pair in relays for t in pair),
                "relay_spikes": sum(len(t) for pair in relays for t in pair),
                **diagnostics[source],
            }
        )

        if learned:
            present = crossed(cohort, conjunction)
            comparisons = [("D_frozen", (source, tau, spread, False))]
            if spread:
                comparisons.append(("D_flat", (source, tau, False, True)))
            if source == "delay_lane":
                comparisons.append(("C_baseline", ("baseline", tau, spread, True)))
            for name, control in comparisons:
                delta, low, high = interval(
                    present - crossed(arms[control], conjunction)
                )
                effects.append(
                    {
                        **label,
                        "control": name,
                        "effect": delta,
                        "lower95": low,
                        "upper95": high,
                        "passes": bool(
                            present.mean() >= 0.5 and delta >= 0.25 and low > 0
                        ),
                    }
                )
    return {"summary.csv": rows, "effects.csv": effects}


def choose(tables):
    rows = {
        (r["tau_us"], r["spread"]): r
        for r in tables["summary.csv"]
        if r["source"] == "delay_lane" and r["learned"]
    }
    chosen = max(
        SETTINGS, key=lambda s: (rows[s]["conjunction"], rows[s]["both_correct"])
    )
    row = rows[chosen]
    return {
        "setting": list(chosen),
        "conjunction": row["conjunction"],
        "pairs_correct": row["both_correct"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("stage", choices=("screen", "confirm"))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    stage = args.stage
    folder = RESULTS / stage
    saved = folder / "observations.json.gz"
    selection = RESULTS / "selection.json"
    frozen = runner.load(selection) if stage == "confirm" else None
    if args.command == "run":
        assert_that(not saved.exists(), "Use a fresh result target")
        inputs = collect(stage)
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
            records = list(
                pool.map(measure, product(inputs, SOURCES, SETTINGS, (True, False)))
            )
        assert_that(checksum(BINARY) == binary, "Binary changed during native run")
        if args.command == "replay":
            assert_that(original["records"] == records, "Native replay differs")
    assert_that(
        [(x["seed"], x["family"]) for x in inputs]
        == list(product(SEEDS[stage], FAMILIES)),
        "Cohort differs",
    )
    tables = analyze(inputs, records)
    if args.command == "run":
        sources = (
            HERE / "PLAN.md",
            Path(__file__),
            LAB / "examples/timed_conjunction.rs",
            LAB / "native_context/schedule.py",
        )
        folder.mkdir(parents=True, exist_ok=True)
        runner.save(
            saved,
            {
                "inputs": inputs,
                "origin_sha": checksum(ORIGIN),
                "sources": {str(p.relative_to(LAB)): checksum(p) for p in sources},
                "D_binary": binary,
                "records": records,
                "decision": frozen,
            },
        )
        for name, rows in tables.items():
            write(folder / name, rows)
        if stage == "screen":
            runner.save(selection, choose(tables))
    else:
        assert_that(original["decision"] == frozen, "Selection changed")
        if stage == "screen":
            assert_that(runner.load(selection) == choose(tables), "Selection changed")
        for name, rows in tables.items():
            with (folder / name).open(newline="", encoding="utf-8") as file:
                table = csv.DictReader(file)
                actual = list(table)
                assert_that(
                    actual == [{k: str(v) for k, v in r.items()} for r in rows],
                    f"Table changed {name}",
                )
    print(f"{args.command}: verified {len(records)} Cortex→D histories at {stage}")


if __name__ == "__main__":
    main()
