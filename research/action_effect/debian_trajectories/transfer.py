"""Probe learned effects at fixed and held-out locations in actual Debian trajectories."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from action_effect.debian_recall import study as native
from baby0.state import fingerprint
from baby0.vm import require
from ndm0.host import execute
from neural_scaling import runner
from selectivity.tables import write

from . import capture as physical
from . import sensor

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "transfer_results"
SEEDS = range(92501, 92505)
REGIMES = ("fixed", "broad")
ARMS = ("paired", "frozen", "shuffled")
LABELS = (*"ab", "wait")
TRAIN_SCENES = ("color", "shape")
MODE = "difference_8"
BLOCKS = 32


def stimuli(manifest, pulses):
    # Validate that the independent sensory replay used the physical journal.
    sensor.describe(manifest, pulses)
    patterns = defaultdict(dict)
    for row in pulses["records"]:
        key = tuple(row["branch"])
        patterns[key[:3]][key[3:]] = row["responses"]
    return {
        (*key, previous): dict(
            zip(
                LABELS,
                [entry[MODE] for entry in sensor.select_triplet(values, previous)],
                strict=True,
            )
        )
        for key, values in patterns.items()
        for previous in (None, "a", "b")
    }


def signatures(pulses):
    return tuple(map(tuple, pulses))


def acquisition(pairs, seed, regime, arm, motors):
    arrangements = [
        key
        for key in pairs
        if key[0] in TRAIN_SCENES
        and key[1] == "acquire"
        and key[3] is None
        and (regime == "broad" or key[2] == "")
    ]
    require(len(arrangements) in (2, 8), "expected balanced acquisition arrangements")
    rng = Random(seed ^ 0x7780B53C)
    layout = rng.sample(arrangements, k=len(arrangements))
    episodes = []
    labels = []
    for block in range(BLOCKS):
        pair = pairs[layout[block % len(layout)]]
        swap = arm == "shuffled" and (block // len(layout)) % 2 == 1
        for action in rng.sample(LABELS, len(LABELS)):
            effect = {"a": "b", "b": "a", "wait": "wait"}[action] if swap else action
            labels.append(action)
            episodes.append(native.make_episode(motors[action], pair[effect]))
    return episodes, set(arrangements), labels


def evaluate(job, outcome, pairs, claims, seen):
    tests = []
    for phase in ("before", "after"):
        traces = outcome[phase]
        prediction = traces[:3]
        interrupted = traces[3:5]
        for key, pulses in pairs.items():
            scene, split, prefix, previous = key
            cut = min(
                (native.WINDOW + t for action in "ab" for t, _ in pulses[action]),
                default=native.WINDOW,
            )
            reference = [
                traces[claims[signatures(pulses[action])]] for action in LABELS
            ]
            desired = [native.carriers(trace, "output", 64_000) for trace in reference]
            guessed = [native.carriers(trace, "output", cut) for trace in prediction]
            clean = not any(
                native.carriers(trace, "output", cut) for trace in interrupted
            )
            viable = bool(
                desired[0]
                and desired[1]
                and native.distinguish(desired)
                and not desired[-1]
            )
            tests.append(
                {
                    "scene": scene,
                    "split": split,
                    "prefix": prefix,
                    "previous": previous or "start",
                    "phase": phase,
                    "novel": int(
                        any(signatures(pulses[a]) not in seen[a] for a in "ab")
                    ),
                    "references_distinct": int(viable),
                    "estimates_distinct": int(native.distinguish(guessed)),
                    "passes": int(viable and guessed == desired and clean),
                    "a_match": int(bool(desired[0]) and guessed[0] == desired[0]),
                    "b_match": int(bool(desired[1]) and guessed[1] == desired[1]),
                    "a_extra": len(set(guessed[0]) - set(desired[0])),
                    "b_extra": len(set(guessed[1]) - set(desired[1])),
                }
            )
        for trace, episode in zip(traces, job["probes"], strict=True):
            native.validate(trace, episode, True)
    return tests


def measure(case, pairs):
    seed, regime, arm = case
    port_order = Random(seed ^ 0x32923DFF).sample(range(16), 16)
    motors = {"a": sorted(port_order[:8]), "b": sorted(port_order[8:]), "wait": []}
    episodes, arrangements, actions = acquisition(pairs, seed, regime, arm, motors)
    seen = {
        a: {signatures(blind[a]) for key, blind in pairs.items() if key in arrangements}
        for a in LABELS
    }
    probes = [native.make_episode(motors[a], []) for a in LABELS]
    probes.extend(native.make_episode(motors[a], [], interrupt_copy=True) for a in "ab")
    claims = {}
    for pulses in pairs.values():
        for row in pulses.values():
            sig = signatures(row)
            if sig not in claims:
                claims[sig] = len(probes)
                probes.append(native.make_episode([], row))
    request = {
        "seed": seed,
        "learning": arm != "frozen",
        "episodes": episodes,
        "probes": probes,
    }
    outcome, cost = execute(request, 120, native.BINARY)
    require(outcome is not None, f"native transfer failed {case}: {cost}")
    require(
        (outcome["cells"], outcome["contacts"]) == (2720, 14992),
        "receiver architecture changed",
    )
    for trace, episode in zip(outcome["acquisition"], episodes, strict=True):
        native.validate(trace, episode, arm == "frozen")
    return {
        "seed": seed,
        "regime": regime,
        "arm": arm,
        "graph": outcome["graph"],
        "exposure_dose": sum(len(e["pulses"]) for e in episodes),
        "actions": actions,
        "request": runner.digest(request),
        "native": runner.digest(outcome),
        "trials": evaluate(request, outcome, pairs, claims, seen),
    }


def summarize(results):
    require(
        [(r["seed"], r["regime"], r["arm"]) for r in results]
        == list(product(SEEDS, REGIMES, ARMS)),
        "incomplete transfer panel",
    )
    groups = defaultdict(list)
    match = defaultdict(list)
    for run in results:
        match[run["seed"], run["regime"]].append(
            (run["graph"], run["exposure_dose"], tuple(run["actions"]))
        )
        for row in run["trials"]:
            if row["split"] == "transfer":
                split = (
                    "new_prefix_first"
                    if row["previous"] == "start"
                    else "new_prefix_second"
                )
            elif row["previous"] != "start":
                split = "acquire_prefix_second"
            elif row["prefix"] == "" and row["scene"] not in TRAIN_SCENES:
                split = "same_position_other_scene"
            else:
                split = "acquire_prefix_first"
            groups[(run["regime"], run["arm"], row["phase"], split)].append(row)
    require(
        all(len(set(pairs)) == 1 for pairs in match.values()),
        "arms differ in dose, motors or graph",
    )
    rows = []
    for key, group in sorted(groups.items()):
        novel = [row for row in group if row["novel"]]
        rows.append(
            dict(zip(("regime", "arm", "phase", "split"), key, strict=True))
            | {
                "n": len(group),
                "novel": len(novel),
                "novel_success": sum(row["passes"] for row in novel),
                **{
                    metric: sum(row[metric] for row in group)
                    for metric in (
                        "passes",
                        "references_distinct",
                        "estimates_distinct",
                        "a_match",
                        "b_match",
                        "a_extra",
                        "b_extra",
                    )
                },
            }
        )
    index = {(r["regime"], r["arm"], r["phase"], r["split"]): r for r in rows}
    baseline = {
        arm: index["fixed", arm, "after", "same_position_other_scene"]["passes"]
        for arm in ARMS
    }
    before = index["fixed", "paired", "before", "same_position_other_scene"]["passes"]
    primary = {arm: index["broad", arm, "after", "new_prefix_first"] for arm in ARMS}
    paired = primary["paired"]
    gate = {
        "baseline": baseline,
        "baseline_passed": baseline["paired"] >= 6
        and all(baseline[a] <= 1 for a in ARMS[1:])
        and before <= 1,
        "transfer": {arm: row["passes"] for arm, row in primary.items()},
        "transfer_n": paired["n"],
        "novel": paired["novel"],
        "novel_success": paired["novel_success"],
        "transfer_passed": (
            2 * paired["passes"] >= paired["n"]
            and paired["novel"] > 0
            and 2 * paired["novel_success"] >= paired["novel"]
            and all(paired["passes"] - primary[a]["passes"] >= 16 for a in ARMS[1:])
        ),
    }
    return rows, gate


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("run", "verify", "replay"))
    command = cli.parse_args().command
    source = physical.verify(runner.load(sensor.RESULTS / "physical.json"))
    pulses = runner.load(sensor.RESULTS / "pulses.json.gz")
    pairs = stimuli(source, pulses)
    observations = RESULTS / "observations.json.gz"
    if command != "run":
        saved = runner.load(observations)
        require(saved["inputs"] == runner.digest(pulses), "physical input changed")
    else:
        RESULTS.mkdir()
    if command == "verify":
        results = saved["results"]
    else:
        binary = fingerprint(native.BINARY)
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(
                pool.map(
                    lambda case: measure(case, pairs), product(SEEDS, REGIMES, ARMS)
                )
            )
        require(fingerprint(native.BINARY) == binary, "native host changed during run")
        if command == "run":
            runner.save(
                observations,
                {"inputs": runner.digest(pulses), "binary": binary, "results": results},
            )
        else:
            require(results == saved["results"], "native transfer replay differed")
    summary, gate = summarize(results)
    if command == "run":
        write(RESULTS / "summary.csv", summary)
        runner.save(RESULTS / "decision.json", gate)
    else:
        require(gate == runner.load(RESULTS / "decision.json"), "unexpected decision")
        with TemporaryDirectory() as work:
            computed = Path(work) / "summary.csv"
            write(computed, summary)
            require(
                computed.read_bytes() == (RESULTS / "summary.csv").read_bytes(),
                "unexpected summary",
            )
    print(len(results), "native transfer histories:", gate)


if __name__ == "__main__":
    main()
