"""Compare a direct motor feature route in continuing, self-chosen Debian replays."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import islice, product
from pathlib import Path
from random import Random
from statistics import median
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_policy import study as room
from ..affordance_protection.study import key_for, nominal_schedule, outcome
from ..affordance_transfer import capture as visual

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SUMMARY = RESULTS / "summary.json"
SEEDS = range(95231, 95239)
APPEARANCES = ("original", "shift")
ARMS = ("local_all", "local_direct", "frozen_direct", "uniform")
CONTROLS = ("local_all", "frozen_direct", "uniform")
WARMUP = 168
DECISIONS = 80


def fixtures():
    original = room.load_fixture()
    return {"original": original, "shift": visual.load_fixture("shift")}


def warmup(seed, original):
    return list(islice(nominal_schedule(seed, original[1]), WARMUP))


def decision(number, current, action, transitions, brakes, proposal=None, receipt=None):
    following, pulses = outcome(transitions, current, action)
    return {"step": number, "before": current, "after": following, "action": action, "brakes": brakes,
            "input_count": len(pulses), "proposal": proposal, "receipt": receipt}


def run_case(case, binary, data):
    seed, appearance, arm = case
    current, tonic, transitions = data[appearance]
    if arm == "uniform":
        rng = Random(seed ^ 0x6E34BA18)
        rows = []
        for number in range(1, DECISIONS + 1):
            row = decision(number, current, rng.choice(room.ACTIONS), transitions, [0] * len(room.ACTIONS))
            rows.append(row)
            current = row["after"]
        return {"seed": seed, "appearance": appearance, "arm": arm, "init": None, "rows": rows, "warmup": []}

    mode = "frozen" if arm == "frozen_direct" else "local"
    routing = "all" if arm == "local_all" else "direct"
    warm = []
    rows = []
    _, original_tonic, original_transitions = data["original"]
    with TemporaryDirectory(prefix="nerva-direct-policy-") as temp, Popen(
        [binary], stdin=PIPE, stdout=PIPE, cwd=temp
    ) as proc:
        def request(kind, **kwargs):
            if kind == "init":
                kwargs.update(effect_protection="local_reserve", motor_feature_input=routing)
            result = exchange(proc, {"op": kind, **kwargs})
            require(result["op"] == kind, f"unexpected {kind} result")
            return result

        init, motor = room.native_policy(request, seed, mode)
        for number, (phase, shown, action, _) in enumerate(warmup(seed, data["original"]), 1):
            require(phase == "original", "warmup used a different environment")
            proposal, _ = motor.propose(original_tonic[shown], number)
            target, pulses = outcome(original_transitions, shown, action)
            receipt = motor.feedback(room.ACTIONS.index(action), pulses, number)
            warm.append({"before": shown, "after": target, "action": action, "input_count": len(pulses),
                         "proposal": runner.digest(proposal), "receipt": runner.digest(receipt)})
        for step in range(1, DECISIONS + 1):
            number = WARMUP + step
            proposal, selected = motor.propose(tonic[current], number)
            action = key_for(selected)
            _, pulses = outcome(transitions, current, action)
            receipt = motor.feedback(selected, pulses, number)
            row = decision(step, current, action, transitions, proposal["brakes"],
                           runner.digest(proposal), runner.digest(receipt))
            rows.append(row)
            current = row["after"]
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native policy terminated unsuccessfully")
    return {"seed": seed, "appearance": appearance, "arm": arm, "init": init, "rows": rows, "warmup": warm}


def cases():
    return list(product(SEEDS, APPEARANCES, ARMS))


def measure(binary):
    files = (binary, Path(__file__), HERE / "PLAN.md", room.CORPUS, Path(room.__file__), visual.ARCHIVE,
             Path(visual.__file__), HERE.parent / "affordance_protection" / "study.py")
    hashes = {str(i) + ":" + p.name: checksum(p) for i, p in enumerate(files)}
    data = fixtures()
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda case: run_case(case, binary, data), cases()))
    require(hashes == {str(i) + ":" + p.name: checksum(p) for i, p in enumerate(files)}, "input changed")
    return {"sources": hashes, "runs": results}


def check_warmup(source, data):
    seed, arm = source["seed"], source["arm"]
    rows = source["warmup"]
    if arm == "uniform":
        require(not rows, "uniform received warmup")
        return
    for row, (_, shown, action, _) in zip(rows, warmup(seed, data["original"]), strict=True):
        target, pulses = outcome(data["original"][2], shown, action)
        require((row["before"], row["after"], row["action"], row["input_count"]) ==
                (shown, target, action, len(pulses)), "warmup changed")


def score(run, scene):
    current, _, transitions = scene
    counts = Counter()
    visited = {current}
    previous_source = None
    for step, row in enumerate(run["rows"], 1):
        action = row["action"]
        after, pulses = outcome(transitions, current, action)
        require((row["step"], row["before"], row["after"], row["input_count"]) ==
                (step, current, after, len(pulses)), "inconsistent policy chronology")
        unbraked = {transitions[current, key][0] for key, braked in zip(room.ACTIONS, row["brakes"], strict=True)
                    if not braked}
        counts["useful"] += current != after
        counts["wait"] += action == "wait"
        counts["returns"] += current != after and after == previous_source
        counts["unseen_unbraked_alternative"] += bool(unbraked - visited)
        if current != after:
            previous_source = current
        visited.add(after)
        current = after
    counts["views"] = len(visited)
    return counts


def analyze(bundle):
    data = fixtures()
    seeds = {}
    totals = defaultdict(Counter)
    budgets = {}
    warm_reference = {}
    for run in bundle["runs"]:
        seed, appearance, arm = run["seed"], run["appearance"], run["arm"]
        require((seed, appearance, arm) not in seeds and len(run["rows"]) == DECISIONS, "unmatched policy")
        if run["init"] is not None:
            require(budgets.setdefault(seed, run["init"]) == run["init"], "different anatomical budget")
        require(warm_reference.setdefault((seed, arm), run["warmup"]) == run["warmup"],
                "appearance variants started from different histories")
        check_warmup(run, data)
        counts = score(run, data[appearance])
        seeds[seed, appearance, arm] = counts
        totals[appearance, arm].update(counts)
    require(set(seeds) == set(cases()), "incomplete trial layout")
    features = "local_direct"
    shift_wins = sum(all(seeds[seed, "shift", features]["views"] > seeds[seed, "shift", other]["views"]
                         for other in CONTROLS) for seed in SEEDS)
    d_views = {appearance: {other: median(seeds[seed, appearance, features]["views"] -
                                         seeds[seed, appearance, other]["views"] for seed in SEEDS)
                           for other in CONTROLS} for appearance in APPEARANCES}
    gate = (shift_wins >= 6 and min(d_views["shift"].values()) >= 2 and d_views["original"]["local_all"] >= -1
            and all(totals["shift", features]["useful"] >= totals["shift", other]["useful"] for other in CONTROLS))
    return {"gate_passed": gate, "shift_wins_vs_all": shift_wins, "paired_view_difference": d_views,
            "totals": [{"appearance": view, "arm": arm, **c} for (view, arm), c in sorted(totals.items())],
            "seeds": [{"seed": seed, "appearance": view, "arm": arm, **c}
                      for (seed, view, arm), c in sorted(seeds.items())]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    if args.mode == "record":
        require(args.binary is not None, "provide a compatible routing host")
        require(not ARCHIVE.exists() and not SUMMARY.exists(), "record would replace an earlier result")
        bundle = measure(args.binary.resolve())
        summary = analyze(bundle)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, bundle)
        runner.save(SUMMARY, summary)
    else:
        bundle = runner.load(ARCHIVE)
        summary = analyze(bundle)
        require(summary == runner.load(SUMMARY), "stored analysis changed")
        if args.mode == "replay":
            require(args.binary is not None, "provide a compatible routing host")
            require(measure(args.binary.resolve()) == bundle, "native policy differs")
    print({k: v for k, v in summary.items() if k != "seeds"})


if __name__ == "__main__":
    main()
