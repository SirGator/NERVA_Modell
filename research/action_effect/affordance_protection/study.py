"""Compare local protection of observed effects in self-directed and switched contexts."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from statistics import median
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_policy import study as base


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
POLICY_SEEDS = range(94831, 94843)
TURNOVER_SEEDS = range(94931, 94935)
CANDIDATES = ("strong_depression", "local_reserve")
PROTECTION = ("standard", *CANDIDATES)
POLICY_ARMS = (*PROTECTION, "frozen", "uniform")
PHASES = ("original", "swapped", "restored")
REVERSED = {"up": "down", "down": "up"}
POLICY_HORIZON = 64


def key_for(index):
    return "wait" if index is None or index == "wait" else base.ACTIONS[index]


def outcome(transitions, state, action, phase="original"):
    if action == "wait":
        return state, []
    mapped = REVERSED.get(action, action) if phase == "swapped" else action
    return transitions[state, mapped]


def nominal_schedule(seed, states):
    order = Random(seed ^ 0x746B115A)
    pairs = list(product(sorted(states), base.ACTIONS))
    for phase in ("original", "original", "swapped", "restored"):
        rows = order.sample(pairs, len(pairs))
        for i, (state, key) in enumerate(rows):
            yield phase, state, key, i + 1 == len(rows)


def run_case(case, binary, start, tonic, transitions):
    protocol, seed, arm = case
    mode = "frozen" if arm == "frozen" else "local"
    protection = arm if arm in PROTECTION else "standard"
    measured = []
    probes = {}
    state = start

    if arm == "uniform":
        random = Random(seed ^ 0x6E34BA18)
        for step in range(1, POLICY_HORIZON + 1):
            action = random.choice(base.ACTIONS)
            after, pulses = outcome(transitions, state, action)
            measured.append({"n": step, "before": state, "action": action, "after": after,
                             "input_count": len(pulses), "brakes": [0] * len(base.ACTIONS)})
            state = after
        return {"seed": seed, "arm": arm, "init": None, "rows": measured, "probes": probes}

    with TemporaryDirectory(prefix="nerva-protection-") as temp, Popen(
        [binary], stdin=PIPE, stdout=PIPE, cwd=temp
    ) as proc:
        def request(kind, **kwargs):
            if kind == "init":
                kwargs["effect_protection"] = protection
            reply = exchange(proc, {"op": kind, **kwargs})
            require(reply["op"] == kind, f"unexpected {kind} reply: {reply}")
            return reply

        init, motor = base.native_policy(request, seed, mode)
        if protocol == "policy":
            schedule = [("original", None, None, False)] * POLICY_HORIZON
        else:
            schedule = list(nominal_schedule(seed, tonic))

        for n, (phase, shown, forced_action, end_phase) in enumerate(schedule, 1):
            if shown is not None:
                state = shown
            proposal, selected = motor.propose(tonic[state], n)
            delivered = base.ACTIONS.index(forced_action) if forced_action is not None else selected
            action = key_for(delivered)
            after, pulses = outcome(transitions, state, action, phase)
            receipt = motor.feedback(delivered, pulses, n)
            measured.append({"n": n, "phase": phase, "before": state, "action": action, "after": after,
                             "brakes": proposal["brakes"], "input_count": len(pulses),
                             "proposal": runner.digest(proposal), "receipt": runner.digest(receipt)})
            state = after

            if end_phase and (phase != "original" or n == 168):
                responses = []
                for image in sorted(tonic):
                    reply = request("probe", tonic=tonic[image])
                    require(reply["opportunity"] == n + 1, "probe changed phase")
                    responses.append({"image": image, "action": key_for(reply["action"]),
                                      "brakes": reply["brakes"], "digest": runner.digest(reply)})
                probes[phase] = responses

        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native protection model ran unsuccessfully")
    return {"seed": seed, "arm": arm, "init": init, "rows": measured, "probes": probes}


def experiment_cases(protocol):
    if protocol == "policy":
        return list(product((protocol,), POLICY_SEEDS, POLICY_ARMS))
    return list(product((protocol,), TURNOVER_SEEDS, PROTECTION))


def measure(protocol, binary):
    start, tonic, transitions = base.load_fixture()
    files = (binary, base.CORPUS, base.STATE_TABLE, Path(base.__file__), Path(__file__), HERE / "PLAN.md")
    hashes = {p.name: checksum(p) for p in files}
    cases = experiment_cases(protocol)
    with ThreadPoolExecutor(max_workers=4) as pool:
        histories = list(pool.map(lambda case: run_case(case, binary, start, tonic, transitions), cases))
    require(hashes == {p.name: checksum(p) for p in files}, "experiment input drifted")
    return {"sources": hashes, "protocol": protocol, "histories": histories}


def check_histories(bundle, tonic, transitions, start):
    protocol = bundle["protocol"]
    seen = set()
    budgets = {}
    for run in bundle["histories"]:
        seed, arm = run["seed"], run["arm"]
        require((protocol, seed, arm) not in seen, "duplicate history")
        seen.add((protocol, seed, arm))
        if run["init"] is not None:
            require(budgets.setdefault(seed, run["init"]) == run["init"], "unmatched native budget")
        state = start
        schedule = ([("original", None, None, False)] * POLICY_HORIZON if protocol == "policy"
                    else list(nominal_schedule(seed, tonic)))
        for step, (row, (phase, shown, action, _)) in enumerate(zip(run["rows"], schedule, strict=True), 1):
            state = shown if shown is not None else state
            chosen = row["action"]
            require(action is None or chosen == action, "turnover phase delivered a different action")
            next_state, pulses = outcome(transitions, state, chosen, phase)
            require((row["n"], row.get("phase", "original"), row["before"], row["after"], row["input_count"])
                    == (step, phase, state, next_state, len(pulses)), "inconsistent trajectory")
            state = next_state
        expected = set(PHASES) if protocol == "turnover" else set()
        require(set(run["probes"]) == expected, "missing phase probes")
        for phase in expected:
            require(sorted(r["image"] for r in run["probes"][phase]) == sorted(tonic), "incomplete probe panel")
    require(seen == set(experiment_cases(protocol)), "incomplete matched panel")


def policy_results(bundle, transitions):
    all_runs = []
    locals_by_seed = {}
    totals = {arm: Counter() for arm in POLICY_ARMS}
    for run in bundle["histories"]:
        arm, seed = run["arm"], run["seed"]
        rows = run["rows"]
        screens = {rows[0]["before"]}
        counts = Counter()
        for row in rows:
            state = row["before"]
            after = row["after"]
            screens.add(after)
            counts["useful"] += state != after
            counts["wait"] += row["action"] == "wait"
            active = [transitions[state, key][0] != state for key in base.ACTIONS]
            brakes = row["brakes"]
            valid_cuts = sum(valid and bool(brake) for valid, brake in zip(active, brakes, strict=True))
            counts["useful_paths"] += sum(active)
            counts["braked_useful"] += valid_cuts
            counts["all_useful_braked"] += valid_cuts == sum(active)
        counts["views"] = len(screens)
        all_runs.append({"seed": seed, "arm": arm, **counts})
        locals_by_seed[seed, arm] = counts
        totals[arm].update(counts)

    baseline = totals["standard"]
    summary = {}
    for arm in CANDIDATES:
        current = totals[arm]
        wins = sum(
            all(locals_by_seed[seed, arm]["views"] > locals_by_seed[seed, compare]["views"]
                for compare in ("frozen", "uniform"))
            for seed in POLICY_SEEDS
        )
        medians = {
            ref: median(locals_by_seed[seed, arm]["views"] - locals_by_seed[seed, ref]["views"] for seed in POLICY_SEEDS)
            for ref in ("frozen", "uniform")
        }
        lower_harm = (5 * current["braked_useful"] * baseline["useful_paths"]
                      <= 4 * baseline["braked_useful"] * current["useful_paths"])
        protect = lower_harm and current["useful"] >= baseline["useful"]
        explore = (
            wins >= 8 and min(medians.values()) >= 2 and current["wait"] <= 8 * len(POLICY_SEEDS)
            and all(current["useful"] > totals[compare]["useful"] for compare in ("frozen", "uniform"))
        )
        summary[arm] = {"protected": protect, "explored": explore, "wins": wins, "median_view_gain": medians}
    passed = [arm for arm in CANDIDATES if summary[arm]["explored"]]
    preferred = max(passed, key=lambda a: (summary[a]["wins"], totals[a]["useful"])) if passed else None
    return {"protocol": "policy", "totals": totals, "gates": summary, "preferred_live": preferred, "runs": all_runs}


def turnover_results(bundle, transitions):
    totals = {}
    per_run = []
    for run in bundle["histories"]:
        for phase in PHASES:
            by_type = {"changed": Counter(), "anchor": Counter(), "other": Counter()}
            choices = Counter()
            for row in run["probes"][phase]:
                state = row["image"]
                choices["useful"] += outcome(transitions, state, row["action"], phase)[0] != state
                choices["wait"] += row["action"] == "wait"
                for key, brake in zip(base.ACTIONS, row["brakes"], strict=True):
                    useful = outcome(transitions, state, key, phase)[0] != state
                    original = outcome(transitions, state, key, "original")[0] != state
                    reversed_use = outcome(transitions, state, key, "swapped")[0] != state
                    kind = "changed" if original != reversed_use else ("anchor" if key not in REVERSED else "other")
                    stats = by_type[kind]
                    stats["useful" if useful else "ineffective"] += 1
                    if brake:
                        stats["braked_useful" if useful else "braked_ineffective"] += 1
            for category, data in by_type.items():
                totals.setdefault((run["arm"], phase, category), Counter()).update(data)
            per_run.append({"seed": run["seed"], "arm": run["arm"], "phase": phase,
                            "choices": choices, "routes": by_type})
    gates = {}
    changes = ("swapped", "restored")
    for arm in CANDIDATES:
        negatives = all(totals[arm, phase, "changed"]["braked_ineffective"]
                        >= totals["standard", phase, "changed"]["braked_ineffective"] - 8 for phase in changes)
        no_new_damage = sum(totals[arm, phase, "changed"]["braked_useful"] for phase in changes) < sum(
            totals["standard", phase, "changed"]["braked_useful"] for phase in changes
        )
        anchors = all(totals[arm, phase, "anchor"]["braked_useful"]
                      <= totals["standard", phase, "anchor"]["braked_useful"] + 8 for phase in PHASES)
        gates[arm] = {"appropriate_inhibition": negatives, "fewer_harmed_routes": no_new_damage,
                      "anchors": anchors, "passed": negatives and no_new_damage and anchors}
    aggregated = [{"arm": arm, "phase": phase, "routes": kind, **counts}
                  for (arm, phase, kind), counts in sorted(totals.items())]
    return {"protocol": "turnover", "totals": aggregated, "gates": gates, "runs": per_run}


def analyze(bundle):
    start, tonic, transitions = base.load_fixture()
    check_histories(bundle, tonic, transitions, start)
    return policy_results(bundle, transitions) if bundle["protocol"] == "policy" else turnover_results(bundle, transitions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    parser.add_argument("protocol", choices=("policy", "turnover"))
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    archive = RESULTS / f"{args.protocol}.json.gz"
    summary = RESULTS / f"{args.protocol}_summary.json"
    if args.mode == "record":
        require(args.binary is not None, "provide the validated protection host")
        RESULTS.mkdir(exist_ok=True)
        require(not archive.exists() and not summary.exists(), "record would replace an earlier result")
        result = measure(args.protocol, args.binary.resolve())
        report = analyze(result)
        runner.save(archive, result)
        runner.save(summary, report)
    else:
        result = runner.load(archive)
        report = analyze(result)
        require(report == runner.load(summary), "stored summary differs")
        if args.mode == "replay":
            require(args.binary is not None, "provide the validated protection host")
            require(measure(args.protocol, args.binary.resolve()) == result, "native history differs on replay")
    print(report["gates"])


if __name__ == "__main__":
    main()
