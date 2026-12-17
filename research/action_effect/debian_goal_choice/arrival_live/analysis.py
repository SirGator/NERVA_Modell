"""External scoring of live goal requests, receipts and full-frame measurements."""

import argparse
from contextlib import ExitStack
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..native import study as native
from . import capture as live


def expected_action(swapped, port):
    if not swapped or port == "wait":
        return port
    return {"a": "b", "b": "a"}[port]


def validate_physical(row, action, refs, swapped):
    key = expected_action(swapped, action)
    response = {} if action == "wait" else {
        "hid": action, "key": key, "hardware": live.lab.QCODE[action],
    }
    reports = [] if action == "wait" else [[action], []]
    return (row["action"] == action and row["reports"] == reports and
            row["event"] == response and row["before"] == row["restored"] == refs["before"] and
            row["after"] == refs["targets"][key])


def slots(seed):
    orders = live.schedule(seed)
    yield {"kind": "start"}
    yield {"kind": "probe", "block": 0}
    for previous, end in zip((0, 72, 96), live.ENDS, strict=True):
        yield {"kind": "layout", "first": previous + 1}
        for block in range(previous + 1, end + 1):
            for action in orders[block]:
                yield {"kind": "training", "block": block, "action": action}
        yield {"kind": "probe", "block": end}
        for mode, goal in live.test_order(seed, end):
            yield {"kind": "trial", "block": end, "mode": mode, "goal": goal}
    yield {"kind": "complete"}


def audit(session, case, cues, views):
    seed, scene, switch = case
    require((session["seed"], session["scene"], session["switch"]) == case, "different guest")
    refs = views[scene]
    inputs = cues[scene]
    groups = live.ports(seed)
    records = session["records"]
    failed = records[-1]["kind"] == "failure"
    reason = records[-1]["reason"] if failed else ""
    actual = records[:-1] if failed else records
    planned = list(slots(seed))
    require(len(actual) <= len(planned) and (failed or len(actual) == len(planned)), "truncated guest")
    trials, starts, activity = [], [], []
    original = None
    swapped = False
    probes = {}
    errors = exposures = 0
    for i, slot in enumerate(planned):
        row = actual[i] if i < len(actual) else None
        kind = slot["kind"]
        if row is not None:
            require(all(row[k] == v for k, v in slot.items()), "unexpected sequence")
        if kind == "start" and row:
            require(row["screen"] == refs["before"] and row["groups"] == groups,
                    "changed initial conditions")
            init = row["initial"]
            require(set(init) == set(live.MODES) and all(t == init["pair"] for t in init.values()),
                    "different initial inventories")
            first = init["pair"]
            require((first["cells"], first["contacts"], first["quorum"]) == (1952, 14608, 6),
                    "wrong graph size")
        if kind == "layout":
            swapped = switch and slot["first"] == 73
            if row:
                ack = row["receipt"]
                if original is None:
                    original = ack["original"]
                errors += int(not (ack["matching_rows"] and ack["original"] == original and
                                   (ack["digest"] != original) == swapped and
                                   ack["layout"] == (["b", "a"] if swapped else ["a", "b"])))
        if kind == "training" and row:
            exposures += 1
            action = slot["action"]
            symbol = expected_action(swapped, action)
            errors += int(not validate_physical(row, action, refs, swapped))
            errors += int(row["pulses"] != inputs[symbol])
            episode = {"motor_ports": groups.get(action, []), "pulses": row["pulses"],
                       "feedback_us": live.FEEDBACK_AT}
            require(set(row["traces"]) == set(live.MODES), "incomplete traces")
            for mode, trace in row["traces"].items():
                native.verify_trace(trace, episode, mode == "frozen")
                activity.append({"seed": seed, "mode": mode, "block": row["block"],
                                 "changes": trace["changes"], "plan": len(trace["plan"]),
                                 "receptors": len(trace["receptors"])})
        if kind == "probe":
            probes = row["decisions"] if row else {}
            for mode, goal in product(live.MODES, live.GOALS):
                decision = probes[mode][goal] if row else None
                if decision:
                    native.verify_trace(decision, {"pulses": inputs[goal],
                                                   "feedback_us": live.FEEDBACK_AT}, True)
                    native.verify_decision(decision, groups)
                if slot["block"] == 0:
                    starts.append({"seed": seed, "scene": scene, "mode": mode, "goal": goal,
                                   "choice": decision["choice"] if decision else "missing"})
        if kind == "trial":
            mode, goal, block = (slot[k] for k in ("mode", "goal", "block"))
            if mode == "random":
                choice = live.random_choices(seed, block)[goal]
            else:
                choice = probes[mode][goal]["choice"] if probes else "missing"
            action = "wait" if choice == "abstain" else choice
            votes = probes[mode][goal]["votes"] if mode != "random" and probes else {}
            ok = bool(row and validate_physical(row, action, refs, swapped))
            errors += int(row is not None and not ok)
            target = refs["targets"][goal]
            trials.append({
                "seed": seed, "scene": scene, "switch": int(switch), "block": block,
                "swapped": int(swapped), "mode": mode, "goal": goal, "motor": choice,
                "votes_a": votes.get("a"), "votes_b": votes.get("b"),
                "action": row["action"] if row else "missing",
                "hardware": row["event"].get("hardware") if row else None,
                "symbol": row["event"].get("key", "wait") if row else "missing",
                "target": target, "after": row["after"] if row else None, "valid": int(ok),
                "correct": int(ok and row["after"] == target),
            })
    return trials, starts, activity, {
        "seed": seed, "scene": scene, "switch": int(switch), "training": exposures,
        "planned_training": 360, "tests": sum(r["action"] != "missing" for r in trials),
        "planned_tests": 45, "errors": errors, "failure": reason,
        "complete": int(not failed and errors == 0),
    }


def results(bundle):
    require(bundle["sources"] == live.sources(), "source or plan changed")
    cues, views = live.physical.load_views()
    require(bundle["references"] == runner.digest((cues, views)), "wrong reference")
    trials, starts, activity, sessions = [], [], [], []
    for guest, case in zip(bundle["sessions"], live.CASES, strict=True):
        rows, first, updates, status = audit(guest, case, cues, views)
        trials.extend(rows)
        starts.extend(first)
        activity.extend(updates)
        sessions.append(status)
    index = {(r["seed"], r["mode"], r["block"], r["goal"]): r for r in trials}
    require(len(index) == len(trials) == 135, "missing planned goals")
    endpoints = []
    histories = []
    for (seed, scene, switch), mode in product(live.CASES, live.ALL):
        complete = []
        for prior, end in zip((0, 72, 96), live.ENDS, strict=True):
            flags = {g: index[seed, mode, end, g]["correct"] for g in live.GOALS}
            group = [r for r in activity if r["seed"] == seed and r["mode"] == mode
                     and prior < r["block"] <= end]
            pair = flags["a"] * flags["b"]
            complete.append(pair * flags["wait"])
            endpoints.append({
                "seed": seed, "scene": scene, "switch": int(switch), "mode": mode,
                "block": end, **flags, "pair": pair, "all": complete[-1],
                "frames": len(group),
                **{k: sum(row[k] for row in group) for k in ("changes", "receptors", "plan")},
            })
        histories.append({"seed": seed, "mode": mode, "switch": int(switch),
                          "at_72": complete[0], "at_96": complete[1], "at_120": complete[2],
                          "joint": int(all(complete))})
    swapped = {mode: sum(r["joint"] for r in histories if r["switch"] and r["mode"] == mode)
               for mode in live.ALL}
    stable = sum(r["joint"] for r in histories if not r["switch"] and r["mode"] == "confirmed")
    control_pairs = sum(r["pair"] for r in endpoints if r["mode"] in ("frozen", "disconnected"))
    initial = sum(r["goal"] == r["choice"] for r in starts
                  if r["mode"] == "confirmed" and r["goal"] in ("a", "b"))
    passed = (all(r["complete"] for r in sessions) and initial == 0 and
              swapped["confirmed"] == 2 > max(swapped["pair"], swapped["random"])
              and control_pairs == 0 and stable == 1)
    gate = {"before_correct": initial, "before_targets": 6, "switch_guests": 2, **swapped,
            "stable_confirmed": stable, "stable_guests": 1, "negative_pairs": control_pairs,
            "negative_tests": 18, "passed": passed}
    accuracy = []
    for switch, mode in product((1, 0), live.ALL):
        chosen = [r for r in endpoints if r["switch"] == switch and r["mode"] == mode]
        matched = [r for r in histories if r["switch"] == switch and r["mode"] == mode]
        accuracy.append({
            "switch": switch, "mode": mode, "guests": len(matched),
            "keys_correct": sum(r["a"] + r["b"] for r in chosen), "keys": 2 * len(chosen),
            "wait_correct": sum(r["wait"] for r in chosen), "wait": len(chosen),
            "joint": sum(r["joint"] for r in matched),
        })
    return {"gate": [gate], "sessions": sessions, "trials": trials, "starts": starts,
            "endpoints": endpoints, "histories": histories, "accuracy": accuracy}


def verify_private(bundle, folder):
    require(runner.load(folder / "sources.json") == {k: v for k, v in bundle.items() if k != "sessions"},
            "private run manifest differs")
    live.model.BIN = live.SENSOR_BINARY
    for guest, case in zip(bundle["sessions"], live.CASES, strict=True):
        root = folder / str(case[0])
        require(live.journal(root, case) == guest, "private journal differs")
        frames = root / "frames"
        hashes, observed = set(), {}
        for row in guest["records"]:
            if row["kind"] not in ("training", "trial"):
                continue
            hashes.update(row[k] for k in ("before", "after", "restored"))
            if row["kind"] == "training":
                pair = row["before"], row["after"]
                if pair not in observed:
                    effect = live.transduce(frames, pair, bands=False)[1]
                    require(not effect["repeat"]["difference_8"], "nonzero repeat")
                    observed[pair] = effect["actual"]["difference_8"]
                require(row["pulses"] == observed[pair], "changed receptor response")
        for key in hashes:
            live.desktop.read_rgb(frames, key)
        print(guest["seed"], len(hashes), "verified RGB frames,", len(observed), "pulse pairs")


def replay(bundle):
    cues, _ = live.physical.load_views()
    with TemporaryDirectory() as work:
        for record in bundle["sessions"]:
            seed = record["seed"]
            clients = None
            folder = Path(work) / str(seed)
            folder.mkdir()
            with ExitStack() as stack:
                for row in record["records"]:
                    if row["kind"] == "start":
                        clients, init = live.panel(folder, stack, seed)
                        require(init == row["initial"], "reconstructed graph differs")
                    elif row["kind"] == "training":
                        require(live.experience(clients, seed, row) == row["traces"],
                                "training trace drift")
                    elif row["kind"] == "probe":
                        require(live.probes(clients, cues[record["scene"]]) == row["decisions"],
                                "probe drift")
            print(seed, "exact native replay", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["write", "verify", "replay"])
    parser.add_argument("--private", type=Path)
    opt = parser.parse_args()
    saved = runner.load(live.ARCHIVE)
    tables = results(saved)
    with TemporaryDirectory() as work:
        for name, items in tables.items():
            dest = live.RESULTS / (name + ".csv")
            path = dest if opt.command == "write" else Path(work) / dest.name
            write(path, items)
            if path != dest:
                require(path.read_bytes() == dest.read_bytes(), "changed table: " + name)
    print(tables["gate"][0], flush=True)
    if opt.private is not None:
        verify_private(saved, opt.private)
    if opt.command == "replay":
        replay(saved)


if __name__ == "__main__":
    main()
