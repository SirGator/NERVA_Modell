"""Autonomous policy replay with recorded, action-contingent physical outcomes."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from itertools import product
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory, TemporaryFile

from action_effect.debian_goal_choice.intrinsic_native.study import binding, reconstruct
from action_effect.debian_goal_choice.saturation import study as physical
from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from selectivity.tables import write
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
RESULTS = HERE / "results"
BINARY = LAB / "target/release/nerva-contextual-motor"
CORPUS = physical.RESULTS / "observations.json.gz"
DETAILS = HERE.parent / "saturation_detail/results/observations.json.gz"
SEEDS = range(94101, 94125)
YOKED = range(94101, 94107)
SCHEDULES = ("blocked", "interleaved")
MODES = ("local", "frozen", "copy_off", "legacy")
RANDOM = ("uniform_ab", "uniform_ab_wait")
COUNTS = ("useful", "ineffective", "wait")
OPPOSITE = {"a": "b", "b": "a"}


def source():
    saturation = runner.load(CORPUS)["data"]
    physical.analyze(saturation)
    calibrated = {
        tuple(r["pair"]): r["calibrated_8"]
        for r in runner.load(DETAILS)["audit"]["pairs"]
    }
    outcomes, tonic = {}, {}
    for r in saturation["records"]:
        key = (r["scene"], r["context"], r["action"])
        pixels = [r["before"], r["after"]]
        outcome = {
            "pulses": calibrated[tuple(pixels)],
            "before": pixels[0],
            "after": pixels[1],
            "event": r["event"],
        }
        require(outcomes.setdefault(key, outcome) == outcome, "Archived repeats differ")
        pulses = r["pulses"]["before"]["contrast_1"]
        require(tonic.setdefault(key[:2], pulses) == pulses, "Prestate code depends on action")
    require(len(outcomes) == 16 and len(tonic) == 4, "Incomplete physical outcome table")
    return outcomes, tonic


def contexts(seed, schedule):
    first = "a" if seed % 2 else "b"
    other = OPPOSITE[first]
    if schedule == "blocked":
        return [first] * 16 + [other] * 16 + [first] * 16
    return [first, other, first] * 16


def classify(action, observed):
    require(observed["event"] == ({} if action == "wait" else {"key": action}), "Action receipt mismatch")
    effect = observed["before"] != observed["after"]
    require(effect == bool(observed["pulses"]), "Effect disagrees with receptor observation")
    if action == "wait":
        require(not effect, "Physical wait rerendered")
        return "wait"
    return "useful" if effect else "ineffective"


@contextmanager
def process(mode, seed, groups):
    with TemporaryFile() as logs, Popen([BINARY], stdin=PIPE, stdout=PIPE, stderr=logs, cwd=HERE) as proc:
        def request(kind, **fields):
            result = exchange(proc, {"op": kind, **fields})
            require(result["op"] == kind, f"Native policy command failed: {kind}, {result}")
            return result
        try:
            init = request("init", seed=seed, mode=mode, motor_groups=groups)
            yield request, init
        finally:
            proc.stdin.close()
            require(proc.wait(timeout=10) == 0, "Native policy process exited with an error")


def proposal(host, groups, op, tonic, step):
    answer = host(op, tonic=tonic)
    times, (action, _) = reconstruct(answer, groups)
    require(answer["quorum_us"] == times and answer["action"] == action, "Action disagrees with native quorums")
    require(answer["opportunity"] == step, "Native opportunity was not advanced exactly once")
    require(answer["feature_count"] == len(answer["features"]), "Inconsistent native feature count")
    return answer


def feedback(host, step, mode, action, observed):
    answer = host("feedback", motor=action, pulses=observed["pulses"])
    require((answer["opportunity"], answer["motor"]) == (step, action), "Native feedback changed action or step")
    expected = [[65_000, "ab".index(action)]] if action in "ab" and mode != "copy_off" else []
    require(answer["motor_copy"] == expected, "Unexpected motor-copy receipt")
    require(answer["effect_packets"] == len(answer["native_effects"]), "Inconsistent effect packet count")
    if mode == "legacy" or not observed["pulses"]:
        require(not answer["observations"] and not answer["native_effects"], "Unexpected effect observation")
    return answer


def compact(step, context, mode, chosen, receipt, table):
    own, actual = chosen["action"], receipt["motor"]
    observed = table["pattern", context, actual]
    return {
        "step": step, "context": context, "arm": mode, "action": own, "feedback_action": actual,
        "outcome": classify(own, table["pattern", context, own]),
        "feedback_outcome": classify(actual, observed),
        "outcome_rgb": observed["after"], "input_pulses": len(observed["pulses"]),
        "changes": chosen["changes"], "brakes": chosen["brakes"], "quorum_us": chosen["quorum_us"],
        "effect_observed": bool(receipt["observations"]), "effect_packets": receipt["effect_packets"],
        "proposal_sha256": runner.digest(chosen), "feedback_sha256": runner.digest(receipt),
    }


def terminal(host, groups, tonic):
    probes = []
    for scene, context in product(physical.SCENES, physical.CONTEXTS):
        row = proposal(host, groups, "probe", tonic[scene, context], 49)
        check = proposal(host, groups, "probe", tonic[scene, context], 49)
        require(row == check, "Diagnostic probe changed the persisted native state")
        probes.append({"scene": scene, "context": context, "action": row["action"],
                       "brakes": row["brakes"], "quorum_us": row["quorum_us"], "sha256": runner.digest(row)})
    return probes


def native(seed, schedule, table, tonic, yoked):
    groups = binding(seed, "intrinsic")
    active = {}
    controls = tuple(f"yoked_{mode}" for mode in MODES[1:]) if yoked and seed in YOKED else ()
    with ExitStack() as stack:
        for name in (*MODES, *controls):
            host, init = stack.enter_context(process(name.removeprefix("yoked_"), seed, groups))
            active[name] = {"host": host, "init": init, "trials": []}
        require(len({runner.digest(r["init"]) for r in active.values()}) == 1, "Native model budgets differ")
        for step, context in enumerate(contexts(seed, schedule), 1):
            proposals = {
                name: proposal(r["host"], groups, "propose", tonic["pattern", context], step)
                for name, r in active.items()
            }
            for name, r in active.items():
                mode = name.removeprefix("yoked_")
                chosen = proposals[name]
                if mode in ("frozen", "copy_off"):
                    require(not chosen["changes"], "A control changed its weights")
                actual = proposals["local"]["action"] if name.startswith("yoked_") else chosen["action"]
                receipt = feedback(r["host"], step, mode, actual, table["pattern", context, actual])
                r["trials"].append(compact(step, context, name, chosen, receipt, table))
        return {
            "seed": seed, "schedule": schedule, "groups": groups,
            "arms": {
                name: {"init": r["init"], "trials": r["trials"], "terminal": terminal(r["host"], groups, tonic)}
                for name, r in active.items()
            },
        }


def random_trials(seed, schedule, table, mode):
    rng = Random(seed ^ (0x71908F55 if mode == "uniform_ab" else 0x4AB9181C))
    choices = ("a", "b") if mode == "uniform_ab" else ("a", "b", "wait")
    result = []
    for step, context in enumerate(contexts(seed, schedule), 1):
        action = rng.choice(choices)
        observed = table["pattern", context, action]
        outcome = classify(action, observed)
        result.append({
            "step": step, "context": context, "arm": mode, "action": action,
            "feedback_action": action, "outcome": outcome,
            "feedback_outcome": outcome, "outcome_rgb": observed["after"],
        })
    return result


def summarize(records, table, yoked):
    require([(r["seed"], r["schedule"]) for r in records] == list(product(SEEDS, SCHEDULES)),
            "Unmatched switches or missing held-out starts")
    rows, terminals = [], []
    for series in records:
        seed, schedule = series["seed"], series["schedule"]
        expected = set(MODES)
        if yoked and seed in YOKED:
            expected.update(f"yoked_{mode}" for mode in MODES[1:])
        require(set(series["arms"]) == expected, "Incorrect policy or matched arm inventory")
        require(series["groups"] == binding(seed, "intrinsic"), "Motor groups changed")
        native_arms = {k: v["trials"] for k, v in series["arms"].items()}
        all_arms = native_arms | {m: random_trials(seed, schedule, table, m) for m in RANDOM}
        for name, trials in sorted(all_arms.items()):
            previous, age, switches = None, 0, 0
            pairs = zip(trials, contexts(seed, schedule), strict=True)
            for index, (row, context) in enumerate(pairs, 1):
                if context != previous:
                    switches += previous is not None
                    age = 0
                else:
                    age += 1
                require((row["step"], row["context"], row["arm"]) == (index, context, name),
                        "Wrong opportunity, action arm, or context")
                expected_action = native_arms["local"][index - 1]["action"] if name.startswith("yoked_") else row["action"]
                expected_rgb = table["pattern", context, expected_action]
                require(
                    row["feedback_action"] == expected_action
                    and row["outcome_rgb"] == expected_rgb["after"]
                    and row["feedback_outcome"] == classify(expected_action, expected_rgb)
                    and row["outcome"] == classify(row["action"], table["pattern", context, row["action"]]),
                    "Execution and counterfactual attributes were mixed",
                )
                rows.append(dict(
                    seed=seed, schedule=schedule, arm=name, step=index, context=context,
                    switch=switches, age=age, action=row["action"], feedback_action=row["feedback_action"],
                    outcome=row["outcome"], feedback_outcome=row["feedback_outcome"],
                ))
                previous = context
        for arm, info in sorted(series["arms"].items()):
            for probe in info["terminal"]:
                terminals.append({"seed": seed, "schedule": schedule, "arm": arm, **{
                    k: probe[k] for k in ("scene", "context", "action")
                }, "outcome": classify(probe["action"], table[probe["scene"], probe["context"], probe["action"]])})

    stats = aggregate(rows, ("seed", "schedule", "arm", "context"))
    visits = aggregate(rows, ("seed", "schedule", "arm", "switch", "context"))
    by_switch = aggregate(
        [{**r, "window": "first" if r["age"] == 0 else "next_three"}
         for r in rows if r["switch"] and r["age"] <= 3],
        ("schedule", "arm", "context", "window"),
    )
    gates, effects = report(rows)
    return {
        "trials.csv": rows, "seeds.csv": stats, "visits.csv": visits, "switches.csv": by_switch,
        "terminal.csv": terminals, "paired.csv": effects,
    }, gates


def aggregate(rows, fields):
    groups = defaultdict(Counter)
    for r in rows:
        groups[tuple(r[f] for f in fields)][r["outcome"]] += 1
    return [
        dict(zip(fields, key, strict=True))
        | {"opportunities": sum(c.values()), **{metric: c[metric] for metric in COUNTS}}
        for key, c in sorted(groups.items())
    ]


def interval(contrasts):
    rng = Random(29961)
    n = len(contrasts)
    draws = sorted(sum(rng.choices(contrasts, k=n)) / n for _ in range(2_000))
    return draws[50], draws[1949]


def contrast_row(schedule, name, values):
    low, high = interval(values)
    return {
        "schedule": schedule, "contrast": name, "seeds": len(values),
        "mean_pp": round(sum(values) / len(values), 6), "low_pp": round(low, 6), "high_pp": round(high, 6),
        "gains": sum(v > 0 for v in values), "losses": sum(v < 0 for v in values),
    }


def report(rows):
    by_seed = {(r["seed"], r["schedule"], r["arm"]): r["useful"]
               for r in aggregate(rows, ("seed", "schedule", "arm"))}
    by_context = {(r["schedule"], r["arm"], r["context"]): r
                  for r in aggregate(rows, ("schedule", "arm", "context"))}
    totals = {(r["schedule"], r["arm"]): r for r in aggregate(rows, ("schedule", "arm"))}
    gates, estimates = {}, []
    comparisons = ("frozen", "uniform_ab", "copy_off", "legacy", "uniform_ab_wait")
    for schedule in SCHEDULES:
        main = totals[schedule, "local"]
        differences = {control: main["useful"] - totals[schedule, control]["useful"] for control in comparisons}
        joint = sum(
            all(by_seed[seed, schedule, "local"] > by_seed[seed, schedule, c] for c in comparisons[:2])
            for seed in SEEDS
        )
        per_context = {x: by_context[schedule, "local", x] for x in physical.CONTEXTS}
        criteria = {
            "minimum_effect_gain": all(differences[m] * 16 >= main["opportunities"] for m in comparisons[:2]),
            "gain_in_both_contexts": all(
                v["useful"] > by_context[schedule, m, x]["useful"]
                for x, v in per_context.items() for m in comparisons[:2]
            ),
            "fewer_ineffective_by_context": all(
                v["ineffective"] < by_context[schedule, "frozen", x]["ineffective"] for x, v in per_context.items()
            ),
            "bounded_wait_by_context": all(v["wait"] * 4 <= v["opportunities"] for v in per_context.values()),
            "joint_seed_improvement": joint >= 16,
        }
        gates[schedule] = {
            "opportunities": main["opportunities"], "local_useful": main["useful"],
            "local_ineffective": main["ineffective"], "local_wait": main["wait"],
            "gain_vs": differences, "joint_seed_wins": joint, **criteria, "passed": all(criteria.values()),
        }
        for control in comparisons:
            effects = [(by_seed[s, schedule, "local"] - by_seed[s, schedule, control]) * (100 / 48) for s in SEEDS]
            estimates.append(contrast_row(schedule, f"local_vs_{control}", effects))
    effects = [(by_seed[s, "interleaved", "local"] - by_seed[s, "blocked", "local"]) * (100 / 48) for s in SEEDS]
    estimates.append(contrast_row("both", "local_interleaved_vs_blocked", effects))
    return gates, estimates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("--yoked", action="store_true", help="include predeclared matched shadow experiences when writing a new archive")
    args = parser.parse_args()
    saved_path = RESULTS / "observations.json.gz"
    table, tonic = source()
    if args.command == "run":
        require(not saved_path.exists(), "Use a fresh result archive")
        yoked = args.yoked
    else:
        require(not args.yoked, "Read commands use the archived yoked option")
        saved = runner.load(saved_path)
        yoked = saved["yoked"]
        for path, digest in saved["sources"].items():
            require(checksum(LAB / path) == digest, f"Archived source changed {path}")
    if args.command == "verify":
        records = saved["records"]
    else:
        binary = checksum(BINARY)
        if args.command == "replay":
            require(binary == saved["binary"], "Use the identical archived native motor binary")
        cases = product(SEEDS, SCHEDULES)
        with ThreadPoolExecutor(max_workers=4) as pool:
            records = list(pool.map(lambda p: native(*p, table, tonic, yoked), cases))
        require(checksum(BINARY) == binary, "Native motor changed while the experiment ran")
        if args.command == "replay":
            require(records == saved["records"], "Closed-loop policy replay differs")
    rows, decision = summarize(records, table, yoked)
    if args.command == "run":
        RESULTS.mkdir(exist_ok=True)
        paths = (CORPUS, DETAILS, HERE / "PLAN.md", Path(__file__),
                 LAB / "action_effect/debian_goal_choice/intrinsic_native/study.py")
        runner.save(saved_path, {
            "sources": {str(p.relative_to(LAB)): checksum(p) for p in paths},
            "binary": binary, "yoked": yoked, "records": records,
        })
        runner.save(RESULTS / "decision.json", decision)
        for name, table_rows in rows.items():
            write(RESULTS / name, table_rows)
    else:
        require(decision == runner.load(RESULTS / "decision.json"), "Closed-loop decision changed")
        with TemporaryDirectory() as work:
            for name, table_rows in rows.items():
                target = Path(work) / name
                write(target, table_rows)
                require(target.read_bytes() == (RESULTS / name).read_bytes(), f"Table changed {name}")
    print("Autonomous archived policy replay:", decision, flush=True)


if __name__ == "__main__":
    main()
