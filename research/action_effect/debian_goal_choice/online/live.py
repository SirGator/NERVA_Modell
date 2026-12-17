"""Perform persistent native acquisition on live RGB feedback and execute its choices."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from dataclasses import replace
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import monotonic

from action_effect.debian_goal_choice import physical as goal
from action_effect.debian_trajectories import capture
from baby0.state import fingerprint
from baby0.vm import guest, require
from baby1_copy.sensory_effect.capture import BINARY as SENSOR_BINARY
from baby1_copy.sensory_effect.capture import capture as transduce
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
PANEL = replace(
    goal.TIMING,
    binary=HERE.parents[2] / "target/release/nerva-debian-timing-goal-online",
    seeds=range(92811, 92815),
    arms=("paired", "frozen", "trace_off", "mixed", "random"),
    results=RESULTS,
)
SCENES = goal.SCENES
GOALS = goal.GOALS
BLOCKS = 32
AT = (0, 8, 16, 24, 32)
FEEDBACK_AT = 25_000
MOTOR_AT = 22_000


def stream(port, operation, **kwargs):
    reply = model.exchange(port.proc, {"op": operation, **kwargs})
    require(reply.get("op") == operation, f"unexpected streaming reply: {reply}")
    return reply


def schedule(scene):
    rng = Random(capture.SCENES[scene][1] ^ 0x55C7916C)
    for block in range(1, BLOCKS + 1):
        for action in rng.sample(GOALS, len(GOALS)):
            yield block, action


def ports(seed):
    assigned = Random(seed ^ 0x413FD65D).sample(range(16), 16)
    return {"a": sorted(assigned[:8]), "b": sorted(assigned[8:])}


def panel(folder, stack):
    participants = {}
    model.BIN = PANEL.binary
    for seed, arm in product(PANEL.seeds, PANEL.arms[:-1]):
        logs = folder / f"{seed}-{arm}"
        logs.mkdir()
        host = stack.enter_context(model.connected(logs, []))
        groups = ports(seed)
        init = stream(
            host,
            "init",
            seed=seed,
            learning=arm != "frozen",
            trace_enabled=arm != "trace_off",
            collapsed_delays=False,
            motor_groups=groups,
        )
        participants[seed, arm] = (host, groups, init)
    model.BIN = SENSOR_BINARY
    return participants


def probe(participants, cue):
    heard = []
    for (seed, arm), (host, _, init) in participants.items():
        for desired in GOALS:
            decision = stream(
                host, "probe", goal={"pulses": cue[desired], "feedback_us": FEEDBACK_AT}
            )["decision"]
            active = [key for key in "ab" if decision["votes"][key] >= init["quorum"]]
            require(
                decision["choice"] == (active[0] if len(active) == 1 else "abstain")
                and not decision["motors"]
                and not decision["changes"],
                "invalid native goal fork",
            )
            heard.append(
                {
                    "seed": seed,
                    "arm": arm,
                    "goal": desired,
                    "motor": decision["choice"],
                    "trace": runner.digest(decision),
                }
            )
    return heard


def acquire(participants, scene, cues, observations):
    snapshots = {0: probe(participants, cues)}
    rows = []
    for (_block, _action), step in zip(schedule(scene), observations, strict=True):
        require(
            (_block, _action) == (step["block"], step["action"]),
            "acquisition order changed",
        )
        require(
            step["pulses"] == cues[_action],
            "physical feedback differed from its calibrated scene",
        )
        receipts = []
        for (seed, arm), (host, groups, _) in participants.items():
            mapped = (
                {"a": "b", "b": "a", "wait": "wait"}[_action]
                if arm == "mixed" and _block % 2 == 0
                else _action
            )
            motor_ports = groups.get(mapped, [])
            trace = stream(
                host,
                "experience",
                episode={
                    "motor_ports": motor_ports,
                    "pulses": step["pulses"],
                    "feedback_us": FEEDBACK_AT,
                },
            )["trace"]
            require(
                trace["motors"] == [[MOTOR_AT, port] for port in motor_ports],
                "motor trace differs from executed ports",
            )
            require(
                trace["receptors"]
                == [[FEEDBACK_AT + t, address] for t, address in step["pulses"]],
                "episode input was lost in receptor drive",
            )
            require(
                arm != "frozen" or not trace["changes"],
                "frozen acquisition changed weights",
            )
            receipts.append(
                {
                    "seed": seed,
                    "arm": arm,
                    "changes": trace["changes"],
                    "trace": runner.digest(trace),
                }
            )
        rows.append({**step, "receipts": receipts})
        index = len(rows)
        if index % len(GOALS) == 0 and _block in AT:
            snapshots[_block] = probe(participants, cues)
    return rows, snapshots


def observe(vm, frames, before, image_ref, scene):
    for block, action in schedule(scene):
        started = monotonic()
        event = capture.key(vm, action)
        after = capture.Image.save(frames, desktop.next_picture(vm, started))
        require(
            after.key == image_ref["targets"][action],
            "physical acquisition response differs",
        )
        record = transduce(frames, [before.key, after.key], bands=False)[1]
        require(
            not record["repeat"]["difference_8"],
            "repeat control produced temporal pulses",
        )
        yield {
            "block": block,
            "action": action,
            "event": event,
            "before": before.key,
            "after": after.key,
            "pulses": record["actual"]["difference_8"],
        }
        if action != "wait":
            capture.erase(vm)
        require(
            desktop.next_picture(vm, monotonic()) == before.content,
            "room reset changed visual state",
        )


def physical_tests(vm, frames, before, prefix, scene, target_images, snapshots):
    tasks = []
    for item in snapshots[32]:
        tasks.append({k: v for k, v in item.items() if k != "trace"})
    for seed in PANEL.seeds:
        rng = Random(seed ^ capture.SCENES[scene][1] ^ 0x90AFCC49)
        tasks.extend(
            {"seed": seed, "arm": "random", "goal": a, "motor": rng.choice("ab")}
            for a in GOALS
        )
    Random(capture.SCENES[scene][1] ^ len(prefix)).shuffle(tasks)
    rows = []
    for item in tasks:
        action = item["motor"] if item["motor"] != "abstain" else "wait"
        begin = monotonic()
        event = capture.key(vm, action)
        after = capture.Image.save(frames, desktop.next_picture(vm, begin))
        require(
            after.key == target_images["targets"][action],
            "unexpected effect of physical readout",
        )
        if action != "wait":
            capture.erase(vm)
        restored = capture.Image.save(frames, desktop.next_picture(vm, monotonic()))
        require(
            restored.content == before.content, "different state after physical test"
        )
        rows.append(
            item
            | {
                "action": action,
                "event": event,
                "before": before.key,
                "after": after.key,
                "target": target_images["targets"][item["goal"]],
                "restored": restored.key,
            }
        )
    return rows


def scene(folder, name, prefix, cues, targets):
    folder.mkdir(mode=0o700)
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    with guest(folder, None, desktop.ORIGIN) as vm, ExitStack() as stack:
        tile, _ = capture.SCENES[name]
        capture.place(vm, tile)
        require(
            vm.act("click", "online-setup")["event"] == {"click": name, "used": True},
            "wrong goal scene",
        )
        capture.place(vm, capture.ERASE)
        capture.erase(vm, used=False)
        for key in prefix:
            capture.key(vm, key)
        before = capture.Image.save(frames, capture.stable(vm))
        require(
            before.key == targets["before"],
            "fresh VM differs from the verified visual baseline",
        )
        clients = panel(folder, stack)
        training, snapshots = acquire(
            clients, name, cues, observe(vm, frames, before, targets, name)
        )
        tests = physical_tests(vm, frames, before, prefix, name, targets, snapshots)
        states = [
            {"seed": seed, "arm": arm, "init": init}
            for (seed, arm), (_, _, init) in clients.items()
        ]
    record = {
        "scene": name,
        "training": training,
        "snapshots": snapshots,
        "tests": tests,
        "initial": states,
    }
    runner.save(folder / "observations.json", record)
    return record


def schedule_summary(records, images):
    traces = defaultdict(Counter)
    for record in records:
        scene_name = record["scene"]
        require(
            len(record["training"]) == BLOCKS * len(GOALS),
            "incomplete online acquisition",
        )
        states = record["initial"]
        inventories = {s["seed"]: s["init"] for s in states if s["arm"] == "paired"}
        require(
            all(state["init"] == inventories[state["seed"]] for state in states),
            "unmatched native inventory",
        )
        for (block, action), logged in zip(
            schedule(scene_name), record["training"], strict=True
        ):
            require(
                (block, action) == (logged["block"], logged["action"]),
                "wrong physical acquisition order",
            )
            require(
                logged["before"] == images[scene_name]["before"]
                and logged["after"] == images[scene_name]["targets"][action],
                "incorrect real acquisition images",
            )
            require(
                logged["event"] == ({} if action == "wait" else {"key": action}),
                "incorrect live motor receipt",
            )
        for block, selection in record["snapshots"].items():
            for entry in selection:
                success = (
                    entry["motor"] == entry["goal"]
                    if entry["goal"] != "wait"
                    else entry["motor"] == "abstain"
                )
                traces[int(block), entry["arm"]][entry["goal"]] += success
    decisions = []
    for seed, arm in product(PANEL.seeds, PANEL.arms):
        phases = {"before": [], "after": []}
        for record in records:
            for phase, block in (("before", "0"), ("after", "32")):
                selection = record["snapshots"][block]
                if arm == "random":
                    controls = {
                        r["goal"]: r["motor"]
                        for r in record["tests"]
                        if r["seed"] == seed and r["arm"] == arm
                    }
                    subset = [
                        (target, controls[target] if phase == "after" else "abstain")
                        for target in GOALS
                    ]
                else:
                    subset = [
                        (r["goal"], r["motor"])
                        for r in selection
                        if r["seed"] == seed and r["arm"] == arm
                    ]
                phases[phase].extend(
                    {"scene": record["scene"], "goal": target, "motor": motor}
                    for target, motor in subset
                )
        decisions.append({"seed": seed, "arm": arm, **phases})
    rows, gate = goal.summarize(
        {
            "decisions": decisions,
            "reference": images,
            "physical": [{"scene": r["scene"], "rows": r["tests"]} for r in records],
        },
        PANEL,
    )
    return (
        rows,
        [
            {
                "block": block,
                "arm": arm,
                "a": counts["a"],
                "b": counts["b"],
                "wait": counts["wait"],
            }
            for (block, arm), counts in sorted(traces.items())
        ],
        gate,
    )


def replay(records, cues):
    with TemporaryDirectory(prefix="nerva-online-native-replay-") as temp:
        for record in records:
            root = Path(temp) / record["scene"]
            root.mkdir()
            with ExitStack() as stack:
                clients = panel(root, stack)
                observed = (
                    {k: v for k, v in step.items() if k != "receipts"}
                    for step in record["training"]
                )
                training, snapshots = acquire(
                    clients, record["scene"], cues[record["scene"]], observed
                )
            require(
                training == record["training"]
                and {str(k): v for k, v in snapshots.items()} == record["snapshots"],
                "ongoing native experience replay changed",
            )


def check_private(root, records):
    model.BIN = SENSOR_BINARY
    for record in records:
        frames = root / record["scene"] / "frames"
        unique = {
            (row["before"], row["after"]): row["pulses"] for row in record["training"]
        }
        for (before, after), pulses in unique.items():
            require(
                transduce(frames, [before, after], bands=False)[1]["actual"][
                    "difference_8"
                ]
                == pulses,
                "recorded online pulses disagree with real RGB",
            )
        for row in record["tests"]:
            for key in ("before", "after", "restored", "target"):
                desktop.read_rgb(frames, row[key])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "summarize", "verify", "replay"))
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    root = args.private.resolve() if args.private else None
    cues, images = goal.load_views(PANEL)
    archive = RESULTS / "observations.json.gz"
    if args.command == "run":
        require(
            root is not None and not RESULTS.exists(),
            "fresh private destination required",
        )
        root.mkdir(mode=0o700)
        before_binary = fingerprint(PANEL.binary)
        with ProcessPoolExecutor(
            max_workers=2, mp_context=get_context("spawn")
        ) as pool:
            jobs = [
                pool.submit(scene, root / name, name, prefix, cues[name], images[name])
                for name, prefix in zip(SCENES, PANEL.probe_prefixes, strict=True)
            ]
            records = [job.result() for job in jobs]
        require(
            fingerprint(PANEL.binary) == before_binary,
            "native host changed during physical run",
        )
        RESULTS.mkdir()
        runner.save(
            archive,
            {
                "observations": records,
                "native": before_binary,
                "source": runner.digest(images),
            },
        )
        records = runner.load(archive)["observations"]
    else:
        saved = runner.load(archive)
        require(saved["source"] == runner.digest(images), "physical references changed")
        records = saved["observations"]
        if args.command == "replay":
            replay(records, cues)
    if root is not None:
        check_private(root, records)
    rows, snapshots, gate = schedule_summary(records, images)
    if args.command in ("run", "summarize"):
        require(not (RESULTS / "decision.json").exists(), "decision already published")
        write(RESULTS / "summary.csv", rows)
        write(RESULTS / "development.csv", snapshots)
        runner.save(RESULTS / "decision.json", gate)
    else:
        require(
            gate == runner.load(RESULTS / "decision.json"), "outcome decision differed"
        )
        with TemporaryDirectory() as work:
            for name, table in (("summary.csv", rows), ("development.csv", snapshots)):
                computed = Path(work) / name
                write(computed, table)
                require(
                    computed.read_bytes() == (RESULTS / name).read_bytes(),
                    "outcome table differed",
                )
    print(
        sum(len(run["training"]) for run in records), "live experiences, outcome:", gate
    )


if __name__ == "__main__":
    main()
