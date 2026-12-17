"""Acquire goal associations from intrinsically proposed real Debian actions."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from itertools import product
import json
from multiprocessing import get_context
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import monotonic

from action_effect.debian_goal_choice import physical as goal
from action_effect.debian_goal_choice.intrinsic_native import study as driver
from action_effect.debian_goal_choice.online import live
from action_effect.debian_trajectories import capture
from baby0.state import fingerprint
from baby0.vm import guest, require
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
RESULTS = HERE / "results"
LEARNER = live.PANEL.binary
SENSOR = live.SENSOR_BINARY
DESIGN = (("pattern", "baa", 93811), ("light", "ababa", 93812))
ARMS = ("paired", "frozen", "trace_off")
PROBES = (0, 32, 64, 96, 128)


def connected(stack, folder, seed):
    groups = driver.binding(seed, "intrinsic")
    model.BIN = driver.BINARY
    drawer = folder / "intrinsic"
    drawer.mkdir()
    motor = stack.enter_context(model.connected(drawer, []))
    info = live.stream(motor, "init", seed=seed, drive=True, motor_groups=groups)
    require(info == driver.META, "Technical motor topology changed")
    model.BIN = LEARNER
    participants = {}
    for arm in ARMS:
        drawer = folder / arm
        drawer.mkdir()
        host = stack.enter_context(model.connected(drawer, []))
        init = live.stream(
            host, "init", seed=seed, learning=arm != "frozen",
            trace_enabled=arm != "trace_off", collapsed_delays=False, motor_groups=groups,
        )
        participants[seed, arm] = (host, groups, init)
    require(len({runner.digest(init) for _, _, init in participants.values()}) == 1, "Different initial learner graphs")
    model.BIN = SENSOR
    return motor, groups, participants


def native_proposal(motor, groups, opportunity):
    row = live.stream(motor, "step")
    q, (action, reason) = driver.reconstruct(row, groups)
    require(
        (row["opportunity"], row["quorum_us"], row["action"], row["reason"])
        == (opportunity, q, action, reason),
        "Native proposal is not supported by its raw motor spikes",
    )
    return row


def feed(participants, action, pulses):
    receipts = []
    for (seed, arm), (host, groups, _) in participants.items():
        ports = groups.get(action, [])
        trace = live.stream(
            host, "experience",
            episode={"motor_ports": ports, "pulses": pulses, "feedback_us": live.FEEDBACK_AT},
        )["trace"]
        require(trace["motors"] == [[live.MOTOR_AT, p] for p in ports], "Learner motor receipt mismatch")
        require(trace["receptors"] == [[live.FEEDBACK_AT + t, a] for t, a in pulses], "Learner receptor receipt mismatch")
        require(arm != "frozen" or not trace["changes"], "Frozen weights changed")
        receipts.append({"seed": seed, "arm": arm, "changes": trace["changes"], "trace": runner.digest(trace)})
    return receipts


def fresh_scene(vm, frames, name, prefix, targets):
    tile, _ = capture.SCENES[name]
    capture.place(vm, tile)
    require(vm.act("click", "intrinsic-setup")["event"] == {"click": name, "used": True}, "Wrong room scene")
    capture.place(vm, capture.ERASE)
    capture.erase(vm, used=False)
    for action in prefix:
        capture.key(vm, action)
    start = capture.Image.save(frames, capture.stable(vm))
    require(start.key == targets["before"], "Fresh guest differs from the archived reference")
    return start


def restore(vm, frames, action):
    if action != "wait":
        capture.erase(vm)
    return capture.Image.save(frames, desktop.next_picture(vm, monotonic()))


def test_menu(scene, seed, final):
    tasks = [{k: v for k, v in r.items() if k != "trace"} for r in final]
    rng = Random(seed ^ 0x528019DE)
    tasks.extend(
        {"seed": seed, "arm": "random", "goal": desired, "motor": rng.choice(("a", "b", "abstain"))}
        for desired in goal.GOALS
    )
    Random(seed ^ capture.SCENES[scene][1]).shuffle(tasks)
    return tasks


def scene(folder, spec, cues, targets):
    name, prefix, seed = spec
    folder.mkdir(mode=0o700)
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    record = {
        "scene": name, "prefix": prefix, "seed": seed,
        "training": [], "snapshots": {}, "tests": [], "failure": None,
    }
    active = "setup"
    try:
        # Keep a partial event journal in the existing private measurement directory.
        with guest(folder, None, desktop.ORIGIN) as vm, ExitStack() as stack, (folder / "progress.jsonl").open("x", buffering=1) as journal:
            baseline = fresh_scene(vm, frames, name, prefix, targets)
            motor, groups, participants = connected(stack, folder, seed)
            record["initial"] = {arm: init for (_, arm), (_, _, init) in participants.items()}
            record["groups"] = groups
            seen = live.probe(participants, cues)
            record["snapshots"]["0"] = seen
            for index in range(1, driver.HORIZON + 1):
                active = f"opportunity {index}"
                proposal = native_proposal(motor, groups, index)
                action = proposal["action"]
                item = {"proposal": proposal, "action": action, "before": baseline.key}
                record["training"].append(item)
                journal.write(json.dumps(item, sort_keys=True) + "\n")
                start = monotonic()
                event = capture.key(vm, action)
                item["event"] = event
                after = capture.Image.save(frames, desktop.next_picture(vm, start))
                item["after"] = after.key
                response = live.transduce(frames, [baseline.key, after.key], bands=False)[1]
                require(not response["repeat"]["difference_8"], "Repeat control produced pulses")
                item["pulses"] = response["actual"]["difference_8"]
                item["receipts"] = feed(participants, action, item["pulses"])
                item["restored"] = restore(vm, frames, action).key
                journal.write(json.dumps(item, sort_keys=True) + "\n")
                require(item["restored"] == baseline.key, "Physical acquisition baseline could not be restored")
                if index in PROBES:
                    record["snapshots"][str(index)] = live.probe(participants, cues)
                if index % 32 == 0:
                    print(name, "opportunities", index, flush=True)

            for item in test_menu(name, seed, record["snapshots"][str(driver.HORIZON)]):
                active = f"physical test {item['arm']}/{item['goal']}"
                motor_action = item["motor"] if item["motor"] != "abstain" else "wait"
                row = {**item, "action": motor_action, "before": baseline.key,
                       "target": targets["targets"][item["goal"]]}
                record["tests"].append(row)
                start = monotonic()
                row["event"] = capture.key(vm, motor_action)
                row["after"] = capture.Image.save(frames, desktop.next_picture(vm, start)).key
                row["restored"] = restore(vm, frames, motor_action).key
                journal.write(json.dumps(row, sort_keys=True) + "\n")
                require(row["restored"] == baseline.key, "Physical probe baseline could not be restored")
    except (OSError, ValueError, RuntimeError) as error:
        record["failure"] = {"at": active, "error": type(error).__name__}
        # Keep details in the private journal only.
        (folder / "failure.txt").write_text(f"{active}: {error}\n")
        print(name, record["failure"], flush=True)
    runner.save(folder / "observations.json", record)
    return record


def replay(records, cues):
    with TemporaryDirectory(prefix="nerva-intrinsic-live-replay-") as work:
        for record in records:
            name, seed = record["scene"], record["seed"]
            if "initial" not in record:
                require(record["failure"] is not None, "Missing native initial state")
                continue
            folder = Path(work) / name
            folder.mkdir()
            with ExitStack() as stack:
                motor, groups, participants = connected(stack, folder, seed)
                require(groups == record["groups"], "Changed replay motor binding")
                require(
                    {arm: init for (_, arm), (_, _, init) in participants.items()} == record["initial"],
                    "Changed learner initialization",
                )
                if "0" in record["snapshots"]:
                    require(live.probe(participants, cues[name]) == record["snapshots"]["0"], "Initial probes changed")
                for index, row in enumerate(record["training"], 1):
                    require(native_proposal(motor, groups, index) == row["proposal"], "Spontaneous action replay changed")
                    if "receipts" in row:
                        require(feed(participants, row["action"], row["pulses"]) == row["receipts"],
                                "Real-effect learner replay changed")
                    if str(index) in record["snapshots"]:
                        require(live.probe(participants, cues[name]) == record["snapshots"][str(index)],
                                "Probed goal state changed")


def check_private(root, records):
    model.BIN = SENSOR
    for record in records:
        frames = root / record["scene"] / "frames"
        unique = {(row["before"], row["after"]): row["pulses"]
                  for row in record["training"] if "pulses" in row}
        for (before, after), pulses in unique.items():
            sensor = live.transduce(frames, [before, after], bands=False)
            require(sensor[1]["actual"]["difference_8"] == pulses, "Physical sensory replay changed")
        for row in record["tests"]:
            for key in ("before", "after", "restored"):
                if key in row:
                    desktop.read_rgb(frames, row[key])


def summarize(records, images):
    require([(r["scene"], r["prefix"], r["seed"]) for r in records] == list(DESIGN),
            "Wrong preregistered participants")
    training, test_rows = [], []
    baseline_success = 0
    for record in records:
        name, seed = record["scene"], record["seed"]
        reference = images[name]
        rows = record["training"]
        if record["failure"] is None:
            require(len(rows) == driver.HORIZON, "Shortened successful acquisition")
        actions = Counter()
        missing, different, sensor_miss = 0, 0, 0
        for index, row in enumerate(rows, 1):
            proposal = row["proposal"]
            times, (action, reason) = driver.reconstruct(proposal, record["groups"])
            require(
                (index, times, action, reason) == (proposal["opportunity"], proposal["quorum_us"], proposal["action"], proposal["reason"])
                and action == row["action"] and row["before"] == reference["before"],
                "Unverified native proposal or guest baseline",
            )
            actions[action] += 1
            if "event" not in row:
                missing += 1
                continue
            require(row["event"] == ({} if action == "wait" else {"key": action}), "Actuation differs from native proposal")
            different += int(row.get("after") != reference["targets"][action])
            sensor_miss += int("receipts" not in row)
        training.append({
            "scene": name, "seed": seed, "planned": driver.HORIZON, "proposed": len(rows),
            "a": actions["a"], "b": actions["b"], "wait": actions["wait"],
            "unconfirmed": missing, "different_visual": different, "missing_learner_receipt": sensor_miss,
            "technical_failure": record["failure"] is not None,
        })
        first = record["snapshots"].get("0", [])
        baseline_success += sum(r["motor"] == r["goal"] for r in first if r["arm"] == "paired" and r["goal"] in "ab")
        last = record["snapshots"].get(str(driver.HORIZON), [])
        if record["failure"] is None:
            require(len(record["tests"]) == len((*ARMS, "random")) * len(goal.GOALS), "Missing physical probes")
        chosen = {(r["arm"], r["goal"]): r["motor"] for r in [*last, *test_menu(name, seed, [])]}
        tests = {(r["arm"], r["goal"]): r for r in record["tests"]}
        require(len(tests) == len(record["tests"]), "Repeated physical target")
        for arm, desired in product((*ARMS, "random"), goal.GOALS):
            row = tests.get((arm, desired), {})
            action = row.get("action")
            executed = row.get("event") == ({} if action == "wait" else {"key": action})
            if row:
                require(row["motor"] == chosen[arm, desired], "Physical action differs from proposed goal choice")
                require(action == (row["motor"] if row["motor"] != "abstain" else "wait"),
                        "Physical actuator used a replacement")
                require(row["target"] == reference["targets"][desired], "Target changed")
            success = bool(executed and row.get("after") == reference["targets"][desired]
                           and action == desired)
            test_rows.append({"scene": name, "seed": seed, "arm": arm, "goal": desired,
                              "action": action, "reached": int(success), "receipt": int(executed)})
    totals = {
        arm: sum(r["reached"] for r in test_rows if r["arm"] == arm and r["goal"] in "ab")
        for arm in (*ARMS, "random")
    }
    quiet = sum(r["reached"] for r in test_rows if r["arm"] == "paired" and r["goal"] == "wait")
    gate = {
        "native_opportunities": sum(r["proposed"] for r in training),
        "planned_opportunities": driver.HORIZON * len(DESIGN),
        "paired": totals["paired"], "random": totals["random"], "frozen": totals["frozen"],
        "trace_off": totals["trace_off"], "quiet_wait": quiet, "before": baseline_success,
        "technical_failures": sum(r["technical_failure"] for r in training),
        "passed": (
            totals["paired"] == 2 * len(DESIGN) and quiet == len(DESIGN)
            and totals["paired"] > totals["random"]
            and max(totals["frozen"], totals["trace_off"], baseline_success) <= 1
            and not any(r["technical_failure"] or r["unconfirmed"] or r["missing_learner_receipt"] for r in training)
        ),
    }
    return {"training.csv": training, "goals.csv": test_rows}, gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "replay"))
    parser.add_argument("--private", type=Path)
    opt = parser.parse_args()
    root = opt.private.resolve() if opt.private else None
    archive = RESULTS / "observations.json.gz"
    cues, images = goal.load_views(goal.TIMING)
    if opt.command == "run":
        require(root is not None and not archive.exists(), "Use a fresh private destination and result archive")
        root.mkdir(mode=0o700)
        binaries = {p.name: fingerprint(p) for p in (driver.BINARY, LEARNER, SENSOR)}
        with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as pool:
            jobs = [pool.submit(scene, root / name, spec, cues[name], images[name])
                    for spec in DESIGN for name in (spec[0],)]
            records = [job.result() for job in jobs]
        require(binaries == {p.name: fingerprint(p) for p in (driver.BINARY, LEARNER, SENSOR)},
                "Native binaries changed during the live experiment")
        RESULTS.mkdir(exist_ok=True)
        runner.save(archive, {
            "records": records, "source": runner.digest({"cues": cues, "images": images}),
            "binaries": binaries,
            "protocol": {file: fingerprint(HERE / file) for file in ("PLAN.md", "study.py")},
        })
    else:
        saved = runner.load(archive)
        require(saved["source"] == runner.digest({"cues": cues, "images": images}), "Archived visual references changed")
        for name, digest in saved["protocol"].items():
            require(fingerprint(HERE / name) == digest, f"Protocol source changed {name}")
        records = saved["records"]
        if opt.command == "replay":
            replay(records, cues)
    if root is not None:
        check_private(root, records)
    tables, gate = summarize(records, images)
    if opt.command == "run":
        for name, rows in tables.items():
            write(RESULTS / name, rows)
        runner.save(RESULTS / "decision.json", gate)
    else:
        require(gate == runner.load(RESULTS / "decision.json"), "Physical feasibility gate changed")
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (RESULTS / name).read_bytes(), f"Table changed {name}")
    print("Physical intrinsic acquisition:", gate)


if __name__ == "__main__":
    main()
