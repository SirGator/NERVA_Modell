"""Test native time-channel recall from equal-dose physical Debian effects."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from action_effect.debian_recall import study as native
from action_effect.debian_trajectories import capture, sensor, transfer
from baby0.vm import require
from ndm0.host import execute
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = HERE / "results"
BINARY = LAB / "target/release/nerva-debian-timing"
PHYSICAL = sensor.RESULTS / "physical.json"
PULSES = sensor.RESULTS / "pulses.json.gz"
SEEDS = range(93511, 93515)
ARMS = ("chronological", "frozen", "shuffled", "collapsed")
ACTIONS = ("a", "b", "wait")
STAGES = ("receptors", "features", "predictor", "output")
TRAIN = ("color", "acquire", "a", None)
PHASES = ("before", "after")


def carriers(pulses):
    return Counter(i for _, i in pulses)


def signature(pulses):
    return tuple(map(tuple, pulses))


def variants(pattern):
    def altered(mode, value):
        def modify(rows):
            ranks = {address: rank for rank, address in enumerate(sorted(carriers(rows)))}
            if mode == "onset":
                return [[t + value, i] for t, i in rows]
            if mode == "relative":
                return sorted([t + (value if ranks[i] % 2 == 0 else -value), i] for t, i in rows)
            require(all(i // 6 % 8 < 7 for _, i in rows), "Horizontal shift crosses a row")
            return [[t, i + 6] for t, i in rows]
        return {action: modify(rows) for action, rows in pattern.items()}

    for variant, value in (("onset", -40), ("onset", 40), ("relative", -1), ("relative", 1), ("tile", 1)):
        yield (variant, str(value)), altered(variant, value)


def conditions():
    physical = capture.verify(runner.load(PHYSICAL))
    stimuli = transfer.stimuli(physical, runner.load(PULSES))
    training = stimuli[TRAIN]
    populations = {("acquisition", "color/acquire/a/start"): training}
    for key, pattern in stimuli.items():
        scene, split, prefix, previous = key
        if split == "transfer":
            kind = "physical_first" if previous is None else "physical_second"
            populations[kind, f"{scene}/{prefix}/{previous or 'start'}"] = pattern
    populations.update(variants(training))
    require(
        Counter(k[0] for k in populations)
        == {"acquisition": 1, "physical_first": 16, "physical_second": 32, "onset": 2, "relative": 2, "tile": 1},
        "Physical holdout inventory changed",
    )
    for condition in populations.values():
        require(
            carriers(condition["a"]) == carriers(condition["b"])
            and condition["a"] != condition["b"]
            and not condition["wait"],
            "Expected two different equal-dose pulse effects and a silent wait",
        )
    return populations


def request(seed, arm, sources):
    draw_ports = Random(seed ^ 0xC58F4121).sample(range(16), 16)
    ports = {"a": sorted(draw_ports[:8]), "b": sorted(draw_ports[8:]), "wait": []}
    order = Random(seed ^ 0x698A7EFD)
    training = sources["acquisition", "color/acquire/a/start"]
    training_episodes = []
    pairings = []
    for block in range(32):
        shuffled = arm == "shuffled" and block % 2
        for action in order.sample(ACTIONS, len(ACTIONS)):
            effect = {"a": "b", "b": "a", "wait": "wait"}[action] if shuffled else action
            pairings.append((action, effect))
            training_episodes.append(native.make_episode(ports[action], training[effect]))
    probes = [native.make_episode(ports[a], []) for a in ACTIONS]
    probes.extend(native.make_episode(ports[a], [], interrupt_copy=True) for a in "ab")
    references = {}
    for pair in sources.values():
        for pulses in pair.values():
            sig = signature(pulses)
            if sig not in references:
                references[sig] = len(probes)
                probes.append(native.make_episode([], pulses))
    job = {
        "seed": seed,
        "learning": arm != "frozen",
        "collapsed_delays": arm == "collapsed",
        "episodes": training_episodes,
        "probes": probes,
    }
    return job, references, pairings


def measure(case, sources):
    seed, arm = case
    job, refs, pairings = request(seed, arm, sources)
    outcome, cost = execute(job, 120, BINARY)
    require(outcome is not None, f"Native timing run failed {case}: {cost}")
    require((outcome["cells"], outcome["contacts"]) == (24_608, 161_296), "Graph budget changed")
    for episode, trace in zip(job["episodes"], outcome["acquisition"], strict=True):
        native.validate(trace, episode, arm == "frozen")
    for phase in PHASES:
        for episode, trace in zip(job["probes"], outcome[phase], strict=True):
            native.validate(trace, episode, True)
    return {
        "seed": seed, "arm": arm, "job": runner.digest(job),
        "dose": sum(len(e["pulses"]) for e in job["episodes"]),
        "pairings": pairings,
        "ref_indices": [[list(k), v] for k, v in refs.items()],
        **outcome,
    }


def early_events(trace, stage, cutoff):
    return tuple((t, i) for t, i in trace[stage] if t < cutoff)


def evaluate(traces, stage, pair, refs):
    cutoff = native.WINDOW + min(t for a in "ab" for t, _ in pair[a])
    targets = [traces[refs[signature(pair[a])]] for a in ACTIONS]
    observed = [native.carriers(r, stage, cutoff) for r in traces[:3]]
    expected = [native.carriers(r, stage, 64_000) for r in targets]
    disrupted = [native.carriers(r, stage, cutoff) for r in traces[3:5]]
    native_distinction = bool(all(expected[:2]) and not expected[2] and native.distinguish(expected))
    return {
        "reference_rasters_distinct": int(native.distinguish([early_events(r, stage, 64_000) for r in targets])),
        "reference_carriers_distinct": int(native_distinction),
        "copy_carriers_distinct": int(native.distinguish(observed)),
        "quiet_wait_and_delay": int(not observed[2] and not any(disrupted)),
        "strict": int(native_distinction and observed == expected and not any(disrupted)),
    }


def summarize(records, sources):
    require(
        [(r["seed"], r["arm"]) for r in records] == list(product(SEEDS, ARMS)),
        "Missing matched runs",
    )
    by_seed = defaultdict(list)
    rows = []
    strict = Counter()
    for r in records:
        seed, arm = r["seed"], r["arm"]
        by_seed[seed].append(r)
        refs = {signature(p): i for p, i in r["ref_indices"]}
        matrix = Counter(tuple(slot) for slot in r["pairings"])
        for action in "ab":
            for effect in "ab":
                dose = 16 if arm == "shuffled" else (32 if action == effect else 0)
                require(matrix[action, effect] == dose, "Unequal shuffled assignment")
        for (split, name), pair in sources.items():
            for phase, stage in product(PHASES, STAGES):
                result = evaluate(r[phase], stage, pair, refs)
                rows.append({
                    "seed": seed, "arm": arm, "split": split, "case": name,
                    "phase": phase, "stage": stage, **result,
                })
                if split == "acquisition" and stage == "output":
                    strict[phase, arm] += result["strict"]

    for runs in by_seed.values():
        reference = runs[0]
        require(
            len({(r["wiring"], r["contacts"], r["cells"], r["dose"]) for r in runs}) == 1
            and all([x[0] for x in r["pairings"]] == [x[0] for x in reference["pairings"]] for r in runs)
            and all((r["graph"] != reference["graph"]) == (r["arm"] == "collapsed") for r in runs),
            "Arms differ in layout, dose, action schedule or unexpected delays",
        )
    groups = defaultdict(list)
    for r in rows:
        groups[r["arm"], r["phase"], r["stage"], r["split"]].append(r)
    metrics = (
        "reference_rasters_distinct", "reference_carriers_distinct",
        "copy_carriers_distinct", "quiet_wait_and_delay", "strict",
    )
    summary = [
        {
            "arm": arm, "phase": phase, "stage": stage, "split": split, "n": len(g),
            **{metric: sum(row[metric] for row in g) for metric in metrics},
        }
        for (arm, phase, stage, split), g in sorted(groups.items())
    ]
    decision = {
        "starts": len(SEEDS),
        "distinct_natural_timing_codes": len({
            tuple(signature(p[a]) for a in ACTIONS)
            for k, p in sources.items() if k[0].startswith("physical")
        }),
        "before": strict["before", "chronological"],
        **{arm: strict["after", arm] for arm in ARMS},
        "passed": (
            strict["after", "chronological"] >= 3
            and strict["before", "chronological"] <= 1
            and all(strict["after", arm] <= 1 for arm in ARMS[1:])
        ),
    }
    return {"trials.csv": rows, "summary.csv": summary}, decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    command = parser.parse_args().command
    sources = conditions()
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
            records = list(pool.map(lambda case: measure(case, sources), cases))
        require(checksum(BINARY) == binary, "Native runtime changed")
        if command == "replay":
            # Round-trip normalization is needed for non-JSON tuples recorded by the driver.
            require(runner.digest(records) == runner.digest(saved["records"]), "Native replay differs")
    tables, decision = summarize(records, sources)
    if command == "run":
        paths = (
            PHYSICAL, PULSES, HERE / "PLAN.md", Path(__file__),
            HERE / "Cargo.toml", HERE / "Cargo.lock", HERE / "src/main.rs",
            Path(native.__file__), Path(sensor.__file__), Path(transfer.__file__),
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
    print(len(records), "native temporal acquisition histories", decision)


if __name__ == "__main__":
    main()
