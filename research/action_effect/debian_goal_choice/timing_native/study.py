"""Learn effects-to-motor associations from equal-dose physical Debian pulses."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from action_effect.debian_goal_choice.native import study as inverse
from action_effect.debian_timing import study as timing
from baby0.vm import require
from ndm0.host import execute
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = timing.LAB
OUT = HERE / "results"
BINARY = LAB / "target/release/nerva-debian-timing-goal-choice"
SEEDS = range(93531, 93535)
ARMS = ("chronological", "frozen", "trace_off", "mixed", "swapped", "collapsed")
ACQUIRE = (("color", "acquire", "a", None), ("shape", "acquire", "a", None))
HOLDOUT = (("pattern", "transfer", "baa", None), ("light", "transfer", "ababa", None))
TRACE_AT = 31_500


def sources():
    physical = timing.capture.verify(runner.load(timing.PHYSICAL))
    measured = timing.transfer.stimuli(physical, runner.load(timing.PULSES))
    training = [measured[key] for key in ACQUIRE]
    probes = {("physical", f"{key[0]}/{key[2]}"): measured[key] for key in HOLDOUT}
    probes.update(timing.variants(training[0]))
    for pulses in (*training, *probes.values()):
        require(
            timing.carriers(pulses["a"]) == timing.carriers(pulses["b"])
            and len(pulses["a"]) == 3
            and pulses["a"] != pulses["b"]
            and not pulses["wait"],
            "Expected equal-dose different temporal input and silent wait",
        )
    return training, probes


def request(seed, arm, training, probes):
    port_order = Random(seed ^ 0x7C83200C).sample(range(16), 16)
    groups = {"a": sorted(port_order[:8]), "b": sorted(port_order[8:])}
    ports = {**groups, "wait": []}
    episode_order = Random(seed ^ 0xEE628AC9)
    episodes, pairings = [], []
    for block in range(32):
        scene = block % len(training)
        inverted = arm == "swapped" or (arm == "mixed" and (block // len(training)) % 2)
        for action in episode_order.sample(timing.ACTIONS, len(timing.ACTIONS)):
            effect = {"a": "b", "b": "a", "wait": "wait"}[action] if inverted else action
            pairings.append((scene, action, effect))
            episodes.append({
                "motor_ports": ports[action],
                "pulses": training[scene][effect],
                "feedback_us": timing.native.WINDOW,
            })
    return {
        "seed": seed,
        "learning": arm != "frozen",
        "trace_enabled": arm != "trace_off",
        "collapsed_delays": arm == "collapsed",
        "motor_groups": groups,
        "episodes": episodes,
        "probes": [
            {"pulses": p[action], "feedback_us": timing.native.WINDOW}
            for p in probes.values()
            for action in timing.ACTIONS
        ],
    }, pairings


def measure(case, training, probes):
    seed, arm = case
    job, pairings = request(seed, arm, training, probes)
    answer, cost = execute(job, 120, BINARY)
    require(answer is not None, f"Native timing inverse failed {case}: {cost}")
    require(
        (answer["cells"], answer["contacts"], answer["quorum"]) == (8_480, 274_192, 6),
        "Native tissue budget changed",
    )
    for result, episode in zip(answer["acquisition"], job["episodes"], strict=True):
        inverse.verify_trace(result, episode, arm == "frozen")
        delayed = [port for t, port in result["plan"] if t == TRACE_AT]
        require(
            delayed == (episode["motor_ports"] if arm != "trace_off" else []),
            "Delayed native motor trace missing or present in the wrong arm",
        )
    for phase in ("before", "after"):
        for result, probe in zip(answer[phase], job["probes"], strict=True):
            inverse.verify_trace(result, probe, True)
            inverse.verify_decision(result, job["motor_groups"])
            require(
                all(t < TRACE_AT for t, _ in result["plan"]),
                "Goal-only choice did not precede the training trace window",
            )
    return {
        "seed": seed,
        "arm": arm,
        "request": runner.digest(job),
        "groups": job["motor_groups"],
        "dose": sum(len(e["pulses"]) for e in job["episodes"]),
        "pairings": pairings,
        **answer,
    }


def quorum_arrival(spikes, ports):
    seen = set()
    for t, p in spikes:
        if p in ports:
            seen.add(p)
        if len(seen) == 6:
            return t
    return None


def analyze(records, probes):
    require(
        [(r["seed"], r["arm"]) for r in records] == list(product(SEEDS, ARMS)),
        "Missing matched runs",
    )
    by_seed = defaultdict(list)
    rows = []
    for r in records:
        seed, arm = r["seed"], r["arm"]
        by_seed[seed].append(r)
        balance = Counter(tuple(slot) for slot in r["pairings"])
        for scene, action, effect in product(range(2), "ab", "ab"):
            expected = 8 if arm == "mixed" else 16 * ((action != effect) == (arm == "swapped"))
            require(balance[scene, action, effect] == expected, "Unbalanced training relation")
        for phase in ("before", "after"):
            raster = iter(r[phase])
            for category, name in probes:
                data = {action: next(raster) for action in timing.ACTIONS}
                choices = [value["choice"] for value in data.values()]
                quiet = not data["wait"]["plan"] and choices[2] == "abstain"
                rows.append({
                    "seed": seed,
                    "arm": arm,
                    "phase": phase,
                    "category": category,
                    "probe": name,
                    "a": choices[0],
                    "b": choices[1],
                    "wait": choices[2],
                    "correct": int(quiet and choices[:2] == ["a", "b"]),
                    "reverse": int(quiet and choices[:2] == ["b", "a"]),
                    "quiet_wait": int(quiet),
                    "a_features": len(data["a"]["features"]),
                    "b_features": len(data["b"]["features"]),
                    "a_quorum_us": quorum_arrival(data["a"]["plan"], r["groups"]["a"]),
                    "b_quorum_us": quorum_arrival(data["b"]["plan"], r["groups"]["b"]),
                    "double_quorum": sum(all(v >= 6 for v in x["votes"].values()) for x in data.values()),
                    "missing_quorum": sum(all(v < 6 for v in data[k]["votes"].values()) for k in "ab"),
                })
            require(next(raster, None) is None, "Extra native goal output")
    for group in by_seed.values():
        reference = group[0]
        require(
            len({(r["cells"], r["contacts"], r["wiring"], r["dose"]) for r in group}) == 1
            and all((r["graph"] != reference["graph"]) == (r["arm"] == "collapsed") for r in group)
            and all([x[:2] for x in r["pairings"]] == [x[:2] for x in reference["pairings"]] for r in group),
            "Group differs in contact inventory, dose, order, or unexpected delays",
        )
    groups = defaultdict(list)
    for r in rows:
        groups[r["arm"], r["phase"], r["category"]].append(r)
    metrics = ("correct", "reverse", "quiet_wait", "double_quorum", "missing_quorum")
    summary = [
        {"arm": arm, "phase": phase, "category": category, "n": len(g),
         **{k: sum(row[k] for row in g) for k in metrics}}
        for (arm, phase, category), g in sorted(groups.items())
    ]
    physical = {(r["arm"], r["phase"]): r for r in summary if r["category"] == "physical"}
    counts = {arm: physical[arm, "after"]["correct"] for arm in ARMS}
    before = physical["chronological", "before"]["correct"]
    reverse = physical["swapped", "after"]["reverse"]
    decision = {
        "starts": len(SEEDS), "physical_pairs": physical["chronological", "after"]["n"],
        "chronological_before": before, **counts, "swapped_reverse": reverse,
        "passes": (
            counts["chronological"] >= 6 and reverse >= 6
            and before <= 1 and all(counts[arm] <= 1 for arm in ARMS[1:])
        ),
    }
    return {"summary.csv": summary, "trials.csv": rows}, decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    command = parser.parse_args().command
    training, probes = sources()
    artifact = OUT / "observations.json.gz"
    if command == "run":
        require(not artifact.exists(), "Use a fresh result target")
        OUT.mkdir(exist_ok=True)
    else:
        saved = runner.load(artifact)
        for path, digest in saved["sources"].items():
            require(checksum(LAB / path) == digest, f"Source changed {path}")
    if command == "verify":
        records = saved["records"]
    else:
        binary = checksum(BINARY)
        with ThreadPoolExecutor(max_workers=4) as pool:
            cases = product(SEEDS, ARMS)
            records = list(pool.map(lambda row: measure(row, training, probes), cases))
        require(checksum(BINARY) == binary, "Native runtime changed")
        if command == "replay":
            require(runner.digest(records) == runner.digest(saved["records"]), "Native replay differs")
    tables, decision = analyze(records, probes)
    if command == "run":
        paths = (
            timing.PHYSICAL, timing.PULSES, HERE / "PLAN.md", Path(__file__),
            HERE / "Cargo.toml", HERE / "Cargo.lock", HERE / "src/main.rs",
            Path(inverse.__file__), Path(timing.__file__), Path(timing.transfer.__file__),
            Path(timing.sensor.__file__),
        )
        runner.save(artifact, {
            "sources": {str(p.relative_to(LAB)): checksum(p) for p in paths},
            "binary": binary,
            "records": records,
        })
        runner.save(OUT / "decision.json", decision)
        for name, rows in tables.items():
            write(OUT / name, rows)
    else:
        require(decision == runner.load(OUT / "decision.json"), "Gate changed")
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (OUT / name).read_bytes(), f"Table changed {name}")
    print(len(records), "native inverse timing histories", decision)


if __name__ == "__main__":
    main()
