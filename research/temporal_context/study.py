"""Measure native context recall across paired timing interventions."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random

from native_context.schedule import CUE_US as BASE_CUE_US
from native_context.schedule import response
from native_context.study import CELLS, DEGREE, LAB, assert_that
from ndm0.host import execute
from neural_scaling import runner
from neural_scaling.fit_models import crossed, interval
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ORIGIN = LAB / "representation_capacity/results/confirm/observations.json.gz"
BINARY = LAB / "target/release/examples/temporal_context"
OLD_BRIDGE = LAB / "capacity_context/results/observations.json.gz"
SEEDS = {"screen": range(90221, 90223), "confirm": range(90223, 90225)}
FAMILIES = range(90231, 90235)
MODES = (
    ("native", 4000, 2200),
    ("integration", 12000, 2200),
    ("association", 4000, 6000),
)
SETTINGS = tuple(product((m[0] for m in MODES), (4000, 24000), (250, 1250)))
BASELINE = SETTINGS[0]
SOURCES = ("E_frozen", "E_plastic", "F_plastic")
CUE_US = 33000
TARGET_US = 34600
PORTS = 96
BUDGET = [CELLS, CELLS * DEGREE]
LIMIT = 90


def collect(stage):
    raw = runner.load(ORIGIN)
    index = {(r["name"], r["seed"], r["family"]): r for r in raw["records"]}
    answer = []
    for seed, family in product(SEEDS[stage], FAMILIES):
        paired = {}
        for file_role, shape in (("fine", "E"), ("stream", "F")):
            r = index[file_role, seed, family]
            result = r["result"]
            assert_that(
                runner.digest(result) == r["sha"], "Published Cortex hash differs"
            )
            assert_that(r["cost"]["exit"] == 0, "Cortex history failed")
            chosen = [
                c for c in result["configurations"] if c["shape"]["name"] == shape
            ]
            assert_that(
                len(chosen) == 1 and chosen[0]["shape"]["cells"] == PORTS,
                "Wrong Cortex form",
            )
            front = result["frontend"]
            front_hash = runner.digest([front["references"], front["probes"]])
            arms = {}
            for arm in chosen[0]["arms"]:
                inv = arm["inventory"]
                assert_that(
                    [inv["cells"], inv["contacts"]] == [880, 9696],
                    "Cortex budget differs",
                )
                roles = {}
                for role in ("references", "probes"):
                    assert_that(len(arm[role]) == 4, "Expected four source scenes")
                    roles[role] = arm[role][:2]
                arms[arm["name"]] = {"wiring": inv["wiring"], "traces": roles}
            assert_that(set(arms) == {"frozen", "plastic"}, "Cortex arm missing")
            paired[shape] = {"native": r["sha"], "front": front_hash, "arms": arms}
        left, right = paired["E"], paired["F"]
        assert_that(left["front"] == right["front"], "E/F probe afferents differ")
        wiring = {
            a["wiring"] for shape in paired.values() for a in shape["arms"].values()
        }
        assert_that(len(wiring) == 1, "E/F Cortex graph differs")
        assert_that(
            left["arms"]["frozen"] == right["arms"]["frozen"], "E/F frozen codes differ"
        )
        answer.append(
            {
                "seed": seed,
                "family": family,
                "E_hash": left["native"],
                "F_hash": right["native"],
                "code": {
                    "E_frozen": left["arms"]["frozen"]["traces"],
                    "E_plastic": left["arms"]["plastic"]["traces"],
                    "F_plastic": right["arms"]["plastic"]["traces"],
                },
            }
        )
    return answer


def request(inputs, source, setting, learned):
    seed, family = inputs["seed"], inputs["family"]
    time, span, gap = setting
    rng = Random(seed * 1013 + family + 90297)
    sites = rng.sample(range(CELLS), CELLS)
    ports = sites[:PORTS]
    cue = sites[PORTS : PORTS + 8]
    outputs = [sites[104:120], sites[120:136]]
    mapping = rng.sample(range(2), 2)
    patterns = inputs["code"][source]
    frames, checks = [], []

    def frame(ctx, include_cue, target=(), probe=False):
        assert_that(
            all(0 <= t < 30_000 and 0 <= i < PORTS for t, i in ctx),
            "Invalid Cortex spike",
        )
        offset = CUE_US - gap - span
        pulses = [(offset + t, ports[i]) for t, i in ctx if t < span]
        if include_cue:
            pulses.extend((CUE_US, i) for i in cue)
        pulses.extend((TARGET_US, i) for i in target)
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
        for mode, cued in (("cue_only", True), ("blank", False)):
            checks.append((len(frames), phase, mode, -1, -1))
            frame([], cued, probe=True)

    test("before")
    for _ in range(12):
        for i in rng.sample(range(2), 2):
            frame(patterns["references"][i], True, target=outputs[mapping[i]])
    for _ in range(12):
        frame([], False)
    test("after")
    job = {"seed": seed + 6000, "time": time, "plastic": learned, "frames": frames}
    return job, checks, outputs, runner.digest([ports, cue, outputs])


def measure(spec):
    inputs, source, setting, learned = spec
    seed, family = inputs["seed"], inputs["family"]
    time, span, gap = setting
    job, checks, outputs, port_hash = request(*spec)
    native, cost = execute(job, LIMIT, BINARY)
    assert_that(native is not None, f"D native failure {cost}")
    contacts = native["src"]
    assert_that([native["cells"], len(contacts)] == BUDGET, "D budget differs")
    assert_that(
        native["frame_us"] == 48_000 and len(native["spikes"]) == len(job["frames"]),
        "D frame differs",
    )
    assert_that(
        (time, native["membrane_tau_us"], native["stdp_window_us"]) in MODES,
        "D time constants differ",
    )
    assert_that(learned or not native["changed"], "D frozen weights changed")
    observations = []
    for index, phase, mode, ctx, expected in checks:
        observed = native["spikes"][index]
        assert_that(observed["changes"] == 0, "Probe learned")
        reply = [(t - CUE_US + BASE_CUE_US, i) for t, i in observed["spikes"]]
        counts, pick = response(reply, outputs)
        observations.append([phase, mode, ctx, expected, pick, *counts])
    for phase in ("before", "after"):
        a, b = [v for v in observations if tuple(v[:2]) == (phase, "duplicated")]
        assert_that(a[4:] == b[4:], "Copied trace changed native response")
    return {
        "seed": seed,
        "family": family,
        "source": source,
        "time": time,
        "span": span,
        "gap": gap,
        "D_plastic": learned,
        "budget": BUDGET,
        "graph": runner.digest([contacts, native["inh"]]),
        "ports": port_hash,
        "pulses": runner.digest(job["frames"]),
        "native": runner.digest(native),
        "probes": observations,
    }


def calls(r, phase, mode):
    rows = [x for x in r["probes"] if tuple(x[:2]) == (phase, mode)]
    assert_that(
        len(rows) == (1 if mode in ("cue_only", "blank") else 2), "Wrong trial count"
    )
    return rows


def success(r, mode, phase="after"):
    return int(all(q[3] == q[4] for q in calls(r, phase, mode)))


def conjunction(r):
    return int(
        all(
            success(r, mode) for mode in ("visual", "cue_only", "context_only", "blank")
        )
    )


def analyze(inputs, records):
    mapping_and_graph, pulse_match, arms = {}, {}, {}
    same_for_old = {
        (r["seed"], r["family"]): r["graph"] for r in runner.load(OLD_BRIDGE)["records"]
    }
    for r in records:
        seed, family = r["seed"], r["family"]
        trial = r["source"], r["time"], r["span"], r["gap"]
        key = seed, family, *trial
        paired = r["ports"], r["graph"]
        assert_that(
            mapping_and_graph.setdefault((seed, family), paired) == paired,
            "Graph or ports changed",
        )
        assert_that(
            pulse_match.setdefault(key, r["pulses"]) == r["pulses"],
            "Pulses changed between frozen and learned",
        )
        assert_that(
            same_for_old.get((seed, family), r["graph"]) == r["graph"],
            "D prior geometry changed",
        )
        arms.setdefault((*trial, r["D_plastic"]), []).append(r)

    diagnostics = {}
    summaries, contrasts = [], []
    for (source, time, span, gap, learned), cohort in arms.items():
        key = source, span
        if key not in diagnostics:
            patterns = [[p for p in r["code"][source]["probes"]] for r in inputs]
            selected = [
                [[event for event in t if event[0] < span] for t in pair]
                for pair in patterns
            ]
            carriers = [[{i for _, i in t} for t in pair] for pair in selected]
            diagnostics[key] = {
                "distinct_replays": sum(a != b for a, b in selected),
                "distinct_carriers": sum(a != b for a, b in carriers),
                "silent_replays": sum(not t for pair in selected for t in pair),
                "pulse_count": sum(len(t) for pair in selected for t in pair),
            }
        probes = [p for r in cohort for p in calls(r, "after", "visual")]
        row = {
            "source": source,
            "time": time,
            "span": span,
            "gap": gap,
            "learned": learned,
        }
        summaries.append(
            {
                **row,
                "pairs": len(cohort),
                "before_correct": sum(success(r, "visual", "before") for r in cohort),
                "pair_correct": sum(success(r, "visual") for r in cohort),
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
        if learned:
            present = crossed(cohort, lambda r: success(r, "visual"))
            same_frozen = arms[(source, time, span, gap, False)]
            frozen = crossed(same_frozen, lambda r: success(r, "visual"))
            base = crossed(
                arms[(source, *BASELINE, True)], lambda r: success(r, "visual")
            )
            for control, opponent in (("frozen", frozen), ("baseline", base)):
                delta, low, high = interval(present - opponent)
                contrasts.append(
                    {
                        **row,
                        "control": control,
                        "effect": delta,
                        "lower95": low,
                        "upper95": high,
                        "transfer_gate": present.mean() >= 0.5
                        and delta >= 0.25
                        and low > 0
                        if control == "frozen"
                        else "",
                        "conjunction_gate": sum(conjunction(r) for r in cohort) >= 4,
                    }
                )
    return {"summary.csv": summaries, "effects.csv": contrasts}


def choose(tables):
    rows = {
        tuple(r[k] for k in ("time", "span", "gap")): r
        for r in tables["summary.csv"]
        if r["source"] == "F_plastic" and r["learned"]
    }
    selected = max(
        SETTINGS, key=lambda s: (rows[s]["conjunction"], rows[s]["pair_correct"])
    )
    row = rows[selected]
    return {
        "setting": list(selected),
        "conjunction": row["conjunction"],
        "pairs_correct": row["pair_correct"],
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
    settings = (
        list(dict.fromkeys((BASELINE, tuple(frozen["setting"]))))
        if frozen
        else SETTINGS
    )
    if args.command == "run":
        assert_that(not saved.exists(), "Use a fresh result target")
        inputs = collect(stage)
    else:
        original = runner.load(saved)
        inputs = original["inputs"]
        assert_that(
            original["origin_sha"] == checksum(ORIGIN), "Published visual data changed"
        )
        for path, digest in original["sources"].items():
            assert_that(checksum(LAB / path) == digest, f"Source changed {path}")
    if args.command == "verify":
        records = original["records"]
    else:
        binary = checksum(BINARY)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            records = list(
                pool.map(measure, product(inputs, SOURCES, settings, (True, False)))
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
            LAB / "examples/temporal_context.rs",
            LAB / "examples/link_learning.rs",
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
