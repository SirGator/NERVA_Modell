"""Replay physical Debian sensor pulses into a native motor-copy graph."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from action_effect.study import assert_that
from ndm0.host import execute
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = HERE / "results"
BINARY = LAB / "target/release/nerva-debian-recall"
PAIRED = LAB / "baby1_copy/paired_debian/observations.json"
SENSOR = LAB / "baby1_copy/sensory_effect/results/observations.json.gz"
SEEDS = range(91511, 91515)
ARMS = ("chronological", "frozen", "swapped", "early", "late", "equal_dose")
ACTION = ("a", "b", "wait")
STAGES = ("receptors", "features", "predictor", "output")
WINDOW = 25_000


def sources():
    grouped = defaultdict(dict)
    observations = runner.load(SENSOR)["paired"]
    for row in runner.load(PAIRED)["records"]:
        key = (row["tile"], row["pointer"])
        action = row["action"]
        assert_that(action not in grouped[key], "Duplicate physical action")
        assert_that(
            row["event"] == ({} if action == "wait" else {"key": action}),
            "Missing physical acknowledgement",
        )
        pair = [row["before"], row["after"]]
        post = observations[runner.digest(pair)][1]
        grouped[key][action] = {
            "pulses": post["actual"]["difference_8"],
            "before": pair[0],
            "after": pair[1],
        }
    assert_that(len(grouped) == 6, "Missing physical triplets")
    for group in grouped.values():
        assert_that(
            set(group) == set(ACTION)
            and len({v["before"] for v in group.values()}) == 1
            and len({v["after"] for v in group.values()}) == 3
            and group["wait"]["before"] == group["wait"]["after"]
            and not group["wait"]["pulses"],
            "Physical matching failed",
        )
    return dict(sorted(grouped.items()))


def first_only(pulses):
    first = {}
    for time, address in pulses:
        first.setdefault(address, time)
    return sorted([t, a] for a, t in first.items())


def make_episode(motor_ports, pulses, feedback_us=WINDOW, interrupt_copy=False):
    return {
        "motor_ports": motor_ports,
        "pulses": pulses,
        "feedback_us": feedback_us,
        "interrupt_copy": interrupt_copy,
    }


def request(seed, physical, arm):
    port_order = Random(seed ^ 0xFDAE8173).sample(range(16), 16)
    ports = {"a": sorted(port_order[:8]), "b": sorted(port_order[8:]), "wait": []}
    pulses = {action: row["pulses"] for action, row in physical.items()}
    trained = (
        {**pulses, "a": pulses["b"], "b": pulses["a"]} if arm == "swapped" else pulses
    )
    if arm == "equal_dose":
        trained = {a: first_only(p) for a, p in trained.items()}
    offset = {"early": WINDOW - 20_000, "late": WINDOW + 20_000}.get(arm, WINDOW)
    order = Random(seed ^ 0x326ACF69)
    actions = [a for _ in range(24) for a in order.sample(ACTION, 3)]
    exposure = [make_episode(ports[a], trained[a], offset) for a in actions]
    target = trained if arm == "equal_dose" else pulses
    probes = {
        **{f"natural_{a}": make_episode([], p) for a, p in pulses.items()},
        **{f"reference_{a}": make_episode([], p) for a, p in target.items()},
        **{f"copy_{a}": make_episode(ports[a], []) for a in ACTION},
        **{f"interrupted_{a}": make_episode(ports[a], [], interrupt_copy=True) for a in "ab"},
    }
    return {
        "seed": seed,
        "learning": arm != "frozen",
        "episodes": exposure,
        "probes": list(probes.values()),
    }, list(probes), actions


def validate(trace, episode, frozen):
    assert_that(trace["motors"] == [[22_000, p] for p in episode["motor_ports"]], "Motor input changed")
    copy_at = 42_400 if episode["interrupt_copy"] else 22_400
    assert_that(trace["copy"] == [[copy_at, p] for p in episode["motor_ports"]], "Native copy failed")
    assert_that(
        trace["receptors"] == [[episode["feedback_us"] + t, a] for t, a in episode["pulses"]],
        "Native replay changed physical sensor pulses",
    )
    if frozen:
        assert_that(not trace["changes"], "Probe or frozen acquisition learned")


def measure(case):
    seed, key, physical, arm = case
    job, names, ordered_actions = request(seed, physical, arm)
    native, cost = execute(job, 120, BINARY)
    assert_that(native is not None, f"Native Debian replay failed {(seed, key, arm)}: {cost}")
    assert_that((native["cells"], native["contacts"]) == (2720, 14992), "Budget differs")
    for trace, episode in zip(native["acquisition"], job["episodes"], strict=True):
        validate(trace, episode, arm == "frozen")
    for phase in ("before", "after"):
        traces = native[phase]
        native[phase] = dict(zip(names, traces, strict=True))
        for trace, episode in zip(traces, job["probes"], strict=True):
            validate(trace, episode, True)
    return {
        "seed": seed,
        "tile": key[0],
        "pointer": key[1],
        "arm": arm,
        "request": runner.digest(job),
        "dose": sum(len(e["pulses"]) for e in job["episodes"]),
        "earliest_feedback": min(WINDOW + t for k in "ab" for t, _ in physical[k]["pulses"]),
        "physical": {k: v["pulses"] for k, v in physical.items()},
        "action_order": ordered_actions,
        **native,
    }


def carriers(trace, stage, cutoff):
    return tuple(sorted({i for t, i in trace[stage] if t < cutoff}))


def distinguish(codes):
    return len(set(codes)) == 3


def score_pair(forks, stage, cutoff, target="reference", invert=False):
    actual = [carriers(forks[f"copy_{a}"], stage, cutoff) for a in ACTION]
    wanted = [carriers(forks[f"{target}_{a}"], stage, 64_000) for a in ACTION]
    if invert:
        wanted[:2] = wanted[:2][::-1]
    quiet = not any(carriers(forks[f"interrupted_{a}"], stage, cutoff) for a in "ab")
    return int(
        all(wanted[:2])
        and not wanted[2]
        and distinguish(wanted)
        and wanted == actual
        and quiet
    )


def summarize(records, cohort):
    counts, paired = [], []
    expected = list(product(SEEDS, cohort, ARMS))
    assert_that(
        [(r["seed"], (r["tile"], r["pointer"]), r["arm"]) for r in records] == expected,
        "Unexpected analysis denominator",
    )
    for k in product(SEEDS, cohort):
        forks = [r for r in records if (r["seed"], (r["tile"], r["pointer"])) == k]
        assert_that(
            len({(r["cells"], r["contacts"], r["graph"]) for r in forks}) == 1
            and len({tuple(r["action_order"]) for r in forks}) == 1
            and len({r["dose"] for r in forks if r["arm"] != "equal_dose"}) == 1,
            "Unmatched exposure controls",
        )
        for r in forks:
            cutoff = r["earliest_feedback"]
            for name in ("before", "after"):
                traces = r[name]
                for stage in STAGES:
                    refs = [traces[f"reference_{a}"][stage] for a in ACTION]
                    copies = [traces[f"copy_{a}"][stage] for a in ACTION]
                    physical = [traces[f"natural_{a}"][stage] for a in ACTION]
                    prefix = lambda rasters: [tuple(tuple(e) for e in p if e[0] < cutoff) for p in rasters]
                    counts.append({
                        "seed": r["seed"],
                        "tile": r["tile"],
                        "pointer": r["pointer"],
                        "arm": r["arm"],
                        "phase": name,
                        "stage": stage,
                        "physical_times_distinct": int(distinguish([tuple(map(tuple, p)) for p in physical])),
                        "reference_times_distinct": int(distinguish([tuple(map(tuple, p)) for p in refs])),
                        "reference_carriers_distinct": int(distinguish([carriers(traces[f"reference_{a}"], stage, 64_000) for a in ACTION])),
                        "early_copy_times_distinct": int(distinguish(prefix(copies))),
                        "early_copy_carriers_distinct": int(distinguish([carriers(traces[f"copy_{a}"], stage, cutoff) for a in ACTION])),
                        "chronological_match": score_pair(traces, stage, cutoff, "natural"),
                        "swapped_match": score_pair(traces, stage, cutoff, "natural", True),
                        "same_dose_match": score_pair(traces, stage, cutoff),
                        "copy_a_count": len(prefix(copies)[0]),
                        "copy_b_count": len(prefix(copies)[1]),
                        "wait_count": len(prefix(copies)[2]),
                    })
        output = [r for r in counts if (r["seed"], (r["tile"], r["pointer"]), r["stage"]) == (*k, "output")]
        values = {(r["arm"], r["phase"]): r for r in output}
        paired.append({
            "seed": k[0],
            "tile": k[1][0],
            "pointer": k[1][1],
            **{arm: values[arm, "after"]["chronological_match"] for arm in ARMS},
            "before": values["chronological", "before"]["chronological_match"],
            "reverse_association": values["swapped", "after"]["swapped_match"],
        })
    totals = []
    metrics = list(counts[0].keys())[6:]
    for arm, phase, stage in product(ARMS, ("before", "after"), STAGES):
        group = [r for r in counts if (r["arm"], r["phase"], r["stage"]) == (arm, phase, stage)]
        totals.append({
            "arm": arm, "phase": phase, "stage": stage, "cases": len(group),
            **{m: sum(r[m] for r in group) for m in metrics},
        })
    sums = {field: sum(row[field] for row in paired) for field in ("before", "reverse_association", *ARMS)}
    net = sums["chronological"] - sums["frozen"]
    decision = {
        "pairs": len(paired), "net_chronological_vs_frozen": net, **sums,
        "passed": (
            sums["chronological"] >= 18 and net >= 12 and sums["before"] <= 1
            and sums["reverse_association"] >= 18 and sums["swapped"] <= 1
            and sums["early"] <= 1 and sums["late"] <= 1
        ),
    }
    return {"summary.csv": totals, "trials.csv": counts, "pairs.csv": paired}, decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    command = parser.parse_args().command
    physical = sources()
    cases = [(s, k, v, a) for s, (k, v), a in product(SEEDS, physical.items(), ARMS)]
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
            records = list(pool.map(measure, cases))
        assert_that(checksum(BINARY) == binary, "Native runtime changed")
        if command == "replay":
            assert_that(records == archive["records"], "Native replay differs")
    tables, decision = summarize(records, physical)
    if command == "run":
        paths = (PAIRED, SENSOR, HERE / "PLAN.md", Path(__file__),
                 HERE / "Cargo.toml", HERE / "Cargo.lock", HERE / "src/main.rs")
        runner.save(saved, {
            "binary": binary,
            "sources": {str(p.relative_to(LAB)): checksum(p) for p in paths},
            "records": records,
        })
        runner.save(OUT / "decision.json", decision)
        for name, rows in tables.items():
            write(OUT / name, rows)
    else:
        assert_that(decision == runner.load(OUT / "decision.json"), "Gate changed")
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                assert_that(target.read_bytes() == (OUT / name).read_bytes(), f"Table changed {name}")
    print(len(records), "native acquisition histories", decision)


if __name__ == "__main__":
    main()
