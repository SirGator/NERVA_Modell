"""Reconstruct every scheduled opportunity, including missing and ineffective activity."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..intrinsic_native.study import reconstruct
from . import capture as live
from . import room


def hid(action):
    if action in room.lab.QCODE:
        return {"hardware": room.lab.QCODE[action], "key": action, "hid": action}
    return {} if action == "wait" else None


def physical(row, action, letter, ref):
    expected_key = action in room.lab.QCODE
    return bool(row and row.get("action") == action and row["event"] == hid(action)
                and row["reports"] == ([[action], []] if expected_key else [])
                and row["elapsed_us"] > 0
                and row.get("refill") == (hid(letter) if expected_key else None)
                and row["before"] == row.get("restored") == ref["before"]
                and row["after"] == ref["after"] and row["pulse"] == ref["feedback"]
                and row["old"] == [] and row["pixels"] == ref["pixels"])


def verdict(action, visible, ok):
    if not ok:
        return "invalid"
    if action == "wait":
        return "wait"
    return "useful" if visible else "ineffective"


def planned(seed):
    yield {"kind": "start"}
    for phase, scene, letter, slots in live.sections(seed):
        yield {"kind": "setup", "phase": phase, "scene": scene, "context": letter}
        for action in ("wait", "idle"):
            yield {"kind": "control", "phase": phase, "action": action}
        for slot in slots:
            yield {"kind": "choice", "slot": slot, "phase": phase}
            for arm in live.order(seed, slot):
                yield {"kind": "attempt", "slot": slot, "arm": arm}
                yield {"kind": "return", "slot": slot, "arm": arm}
    yield {"kind": "complete"}


def check_receipt(receipt, name, slot, attempt):
    mode = name.removeprefix("yoked_")
    motor = attempt["event"].get("hid", "wait")
    copied = [[65000, "ab".index(motor)]] if motor in ("a", "b") and mode != "copy_off" else []
    require(receipt["op"] == "feedback" and receipt["motor"] == motor
            and receipt["opportunity"] == slot, "incorrect time or motor channel")
    require(receipt["motor_copy"] == copied, "wrong efference")
    require(len(receipt["native_effects"]) == receipt["effect_packets"], "wrong pulse count")
    if mode == "legacy" or not attempt["pulse"]:
        require(not receipt["observations"] and not receipt["native_effects"], "unexpected response")


def audit(session, references):
    seed = session["seed"]
    groups = live.groups(seed)
    actual = session["records"]
    failed = actual[-1]["kind"] == "failure"
    reason = actual[-1]["reason"] if failed else ""
    actual = actual[:-1] if failed else actual
    expected = list(planned(seed))
    require(len(actual) <= len(expected) and (failed or len(actual) == len(expected)), "bad length")
    errors = controls = setups = proposals = receipts = 0
    trials = []
    for i, stage in enumerate(expected):
        kind = stage["kind"]
        row = actual[i] if i < len(actual) else None
        if row:
            require(all(row[k] == v for k, v in stage.items()), "sequence changed")
        if kind == "start" and row:
            require(groups == row["groups"], "different ports")
            initial = row["initial"]
            require(set(initial) == set(live.MODES + live.YOKED), "incomplete panel")
            require(all(r == initial["local"] for r in initial.values()), "different architecture")
            init = initial["local"]
            require((init["quorum"], init["frame_us"]) == (6, 94000), "changed motor protocol")
            require((init["cells"], init["contacts"]) == (26997, 87952), "changed graph size")
        elif kind == "setup":
            phase, scene, letter = stage["phase"], stage["scene"], stage["context"]
            first = references[scene, letter, "idle"]
            if row:
                setups += 1
                errors += int(row["before"] != first["before"] or row["receipts"] != [hid(letter)] * 48)
        elif kind == "control" and row:
            action = stage["action"]
            controls += 1
            errors += int(not physical(row, action, letter, references[scene, letter, action]))
        elif kind == "choice":
            slot = stage["slot"]
            probe = slot > 48
            choices = row["proposals"] if row else {}
            if row:
                errors += int(row["before"] != first["before"] or row["tonic"] != first["tonic"])
                require(set(choices) == set(live.MODES + live.YOKED), "incomplete choice")
                proposals += len(choices)
                if slot == 1:
                    require(all(c == choices["local"] for c in choices.values()),
                            "different initial activity")
                for name, choice in choices.items():
                    require(choice["opportunity"] == min(slot, 49), "changed simulation clock")
                    require(len(choice["features"]) == choice["feature_count"]
                            and all(0 <= t <= 64000 and 0 <= p < 16 for t, p in choice["spikes"]),
                            "wrong feature count or spike timing")
                    if name.removeprefix("yoked_") in ("frozen", "copy_off"):
                        require(not choice["changes"], "unexpected plasticity")
                    times, (action, _) = reconstruct(choice, groups)
                    require(choice["action"] == action and choice["quorum_us"] == times,
                            "action differs from the native spike quorums")
                    require(choice["op"] == ("probe" if probe else "propose"), "probe mutated")
            for arm in live.YOKED:
                choice = choices.get(arm, {})
                action = choice.get("action", "missing")
                # Counterfactual classification only. The physical action is local's.
                ref = references.get((scene, letter, action))
                trials.append(trial(seed, slot, phase, scene, letter, arm, choice, action,
                                    verdict(action, bool(ref and ref["before"] != ref["after"]),
                                            bool(choices))))
        elif kind == "attempt":
            attempt = row
        elif kind == "return":
            arm = stage["arm"]
            choice = choices.get(arm, {})
            action = live.random_action(seed, slot) if arm == "random" else choice.get("action", "missing")
            result = attempt | row if attempt and row else None
            ok = physical(result, action, letter, references.get((scene, letter, action)))
            if attempt:
                errors += int(not ok)
            if row:
                targets = () if probe or arm == "random" else (
                    ("local", *live.YOKED) if arm == "local" else (arm,))
                require(set(row["feedback"]) == set(targets), "misrouted feedback")
                for name, receipt in row["feedback"].items():
                    check_receipt(receipt, name, slot, attempt)
                receipts += len(targets)
            outcome = verdict(action, bool(result and result["before"] != result["after"]), ok)
            trials.append(trial(seed, slot, phase, scene, letter, arm, choice,
                                action if attempt else "missing", outcome))
    report = {"seed": seed, "complete": not failed, "failure": reason, "errors": errors,
              "setups": setups, "controls": controls, "proposals": proposals, "receipts": receipts}
    return trials, report


def trial(seed, slot, phase, scene, letter, arm, choice, action, outcome):
    return {"seed": seed, "slot": slot, "phase": phase, "scene": scene, "context": letter,
            "arm": arm, "action": action, "outcome": outcome, "spikes": len(choice.get("spikes", [])),
            "features": choice.get("feature_count", 0), "changes": choice.get("changes", 0),
            "brake_a": choice.get("brakes", {}).get("a", 0),
            "brake_b": choice.get("brakes", {}).get("b", 0)}


def counts(rows):
    tally = Counter(r["outcome"] for r in rows)
    return {"n": len(rows), **{s: tally[s] for s in ("useful", "ineffective", "wait", "invalid")},
            "spikes": sum(r["spikes"] for r in rows), "changes": sum(r["changes"] for r in rows)}


def aggregate(rows, *columns):
    groups = {}
    for row in rows:
        key = tuple(row[k] for k in columns)
        groups.setdefault(key, []).append(row)
    return [dict(zip(columns, key)) | counts(group) for key, group in sorted(groups.items())]


def decision(rows, reports):
    def score(arm, **filters):
        return counts([r for r in rows if r["arm"] == arm and
                       all(r[k] == v for k, v in filters.items())])

    technical = (all(r["complete"] and r["errors"] == 0 for r in reports)
                 and not any(r["outcome"] == "invalid" for r in rows))
    contexts = {}
    for c, n in (("a", 80), ("b", 64)):
        local, frozen, random = [score(m, context=c) for m in ("local", "frozen", "random")]
        require(local["n"] == frozen["n"] == random["n"] == n, "wrong planned opportunities")
        du = local["useful"] - frozen["useful"]
        dr = local["useful"] - random["useful"]
        reduction = frozen["ineffective"] - local["ineffective"]
        contexts[c] = {"n": n, "useful_over_frozen": du, "useful_over_random": dr,
                       "fewer_ineffective_than_frozen": reduction, "wait": local["wait"],
                       "passed": min(du, dr) * 16 >= n and reduction > 0 and 4 * local["wait"] <= n}
    starts = []
    for seed in live.SEEDS:
        local, frozen, random = [score(m, seed=seed)["useful"] for m in ("local", "frozen", "random")]
        reuse = all(score("local", seed=seed, phase=p)["useful"] > 0 for p in (1, 3))
        starts.append({"seed": seed, "local": local, "frozen": frozen, "random": random,
                       "reuse": reuse, "passed": reuse and local > max(frozen, random)})
    return {"technical": technical, "contexts": contexts, "starts": starts,
            "passed": technical and all(r["passed"] for r in contexts.values()) and
            sum(r["passed"] for r in starts) >= 2}


def diagnostics(sessions):
    """Descriptive observations during live acquisition, never an input to a policy."""
    totals = {name: Counter() for name in live.MODES + live.YOKED}
    for session in sessions:
        for record in session["records"]:
            if record["kind"] == "choice" and record["slot"] <= 48:
                choices = record["proposals"]
                for name, response in choices.items():
                    totals[name].update(
                        proposals=1,
                        same_action_as_local=int(response["action"] == choices["local"]["action"]),
                        same_spikes_as_local=int(response["spikes"] == choices["local"]["spikes"]),
                        brake_a=response["brakes"]["a"], brake_b=response["brakes"]["b"],
                    )
            if record["kind"] == "return":
                for name, feedback in record["feedback"].items():
                    totals[name].update(
                        feedback=1, copies=len(feedback["motor_copy"]),
                        downstream_spikes=len(feedback["native_effects"]),
                        observations=len(feedback["observations"]),
                    )
    return [{"arm": arm, **counts} for arm, counts in totals.items()]


def summarize(data):
    require(data["sources"] == live.sources(), "acquisition dependencies differ")
    refs = room.reference()
    require(data["threshold"] == room.THRESHOLD and
            runner.digest([[*k, r] for k, r in sorted(refs.items())]) == data["references"],
            "different calibrated sensor or references")
    require(tuple(s["seed"] for s in data["sessions"]) == live.SEEDS, "wrong guests")
    reports, trials = [], []
    for session in data["sessions"]:
        rows, summary = audit(session, refs)
        reports.append(summary)
        trials.extend(rows)
    physical_learning = [r for r in trials if r["slot"] <= 48 and r["arm"] in live.ALL]
    yoked = [r for r in trials if r["slot"] <= 48 and r["arm"] in live.YOKED]
    probes = [r for r in trials if r["slot"] > 48]
    require(len(physical_learning) == 864 and len(yoked) == 576 and len(probes) == 108,
            "incomplete planned opportunities")
    tables = {"sessions.csv": reports, "physical.csv.gz": physical_learning,
              "context.csv": aggregate(physical_learning, "context", "arm"),
              "phase.csv": aggregate(physical_learning, "seed", "phase", "context", "arm"),
              "total.csv": aggregate(physical_learning, "arm"),
              "yoked.csv": aggregate(yoked, "context", "arm"),
              "yoked_decisions.csv.gz": yoked, "probes.csv": probes,
              "native.csv": diagnostics(data["sessions"]),
              "entry.csv": [r for r in physical_learning if r["slot"] in (1, 17, 33)]}
    return tables, decision(physical_learning, reports)


def replay(session, private):
    seed = session["seed"]
    if private:
        require(live.journal(private, seed) == session, "private journal differs")
        frames = private / str(seed) / "frames"
    seen = set()
    with TemporaryDirectory() as work, ExitStack() as stack:
        clients, initial = live.panel(Path(work), stack, seed)
        for row in session["records"]:
            kind = row["kind"]
            if kind == "start":
                require(initial == row["initial"], "native inventory changed")
            if kind == "choice":
                tonic = row["tonic"]
                if private:
                    key = row["before"]
                    require(room.tonic(frames, key, key) == tonic, "changed tonic signal")
                proposals = live.propose(clients, row["slot"], tonic)
                require(proposals == row["proposals"], "native decision or activity changed")
            if kind in ("control", "attempt") and private:
                pair = row["before"], row["after"]
                if pair not in seen:
                    signals = room.feedback(*(room.desktop.read_rgb(frames, key) for key in pair))
                    require(all(row[k] == v for k, v in signals.items()), "changed phasic signal")
                    seen.add(pair)
            if kind == "attempt":
                action = row
            if kind == "return":
                receipts = live.commit(clients, row["arm"], action) if row["slot"] <= 48 else {}
                require(row["feedback"] == receipts, "changed neural feedback")
    print(seed, "native replay exact", "with private RGB" if private else "from archived pulses",
          flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify", "replay"))
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    saved = runner.load(live.ARCHIVE)
    tables, gate = summarize(saved)
    if args.command == "write":
        for name, rows in tables.items():
            write(live.RESULTS / name, rows)
        runner.save(live.RESULTS / "gate.json", gate)
    else:
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (live.RESULTS / name).read_bytes(), "changed " + name)
            require(gate == runner.load(live.RESULTS / "gate.json"), "changed criteria")
    print(gate, flush=True)
    if args.command == "replay":
        with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as pool:
            jobs = [pool.submit(replay, session, args.private) for session in saved["sessions"]]
            for job in jobs:
                job.result()


if __name__ == "__main__":
    main()
