"""Execute a learned native motor choice in a fresh offline Debian guest."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import monotonic

from action_effect.debian_recall import study as recall
from action_effect.debian_trajectories import capture, sensor, transfer
from baby0.state import fingerprint
from baby0.vm import guest, require
from context_desktop_loop import study as desktop
from ndm0.host import execute
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
BINARY = HERE.parents[1] / "target/release/nerva-debian-goal-choice"
SCENES = ("pattern", "light")
SEEDS = range(92711, 92715)
ARMS = ("paired", "frozen", "trace_off", "mixed", "swapped", "random")
GOALS = ("a", "b", "wait")


@dataclass(frozen=True)
class Panel:
    binary: Path
    results: Path
    seeds: range
    arms: tuple[str, ...]
    acquisition_prefix: str
    probe_prefixes: tuple[str, ...]
    timing: bool = False


STANDARD = Panel(BINARY, RESULTS, SEEDS, ARMS, "", ("", ""))
TIMING = Panel(
    HERE.parents[1] / "target/release/nerva-debian-timing-goal-choice",
    HERE / "timing_results",
    range(92721, 92725),
    (*ARMS, "collapsed"),
    "a",
    ("baa", "ababa"),
    timing=True,
)


def load_views(panel=STANDARD):
    manifest = capture.verify(runner.load(sensor.RESULTS / "physical.json"))
    pulses = runner.load(sensor.RESULTS / "pulses.json.gz")
    patterns = transfer.stimuli(manifest, pulses)
    inputs = {
        tile: patterns[tile, "acquire", panel.acquisition_prefix, None]
        for tile in transfer.TRAIN_SCENES
    }
    prefixes = dict(zip(SCENES, panel.probe_prefixes, strict=True))
    phase = "transfer" if panel.timing else "acquire"
    images = {}
    for run in manifest["runs"]:
        tile = run["scene"]
        if tile not in prefixes:
            continue
        prefix = prefixes[tile]
        inputs[tile] = patterns[tile, phase, prefix, None]
        initial = next(
            group
            for group in run["groups"]
            if group["prefix"] == prefix and group["split"] == phase
        )
        successors = {}
        for branch in initial["branches"]:
            first = branch["steps"][0]
            successors[first["action"]] = first["after"]
        images[tile] = {"before": initial["before"], "targets": successors}
    require(len(images) == 2, "incomplete real target reference")
    return inputs, images


def choices(case, inputs, panel=STANDARD):
    seed, arm = case
    rng = Random(seed ^ 0x1504F6A2)
    ordered = rng.sample(range(16), 16)
    motors = {"a": sorted(ordered[:8]), "b": sorted(ordered[8:]), "wait": []}
    training = []
    for block in range(32):
        pair = inputs[transfer.TRAIN_SCENES[block % len(transfer.TRAIN_SCENES)]]
        swap = arm == "swapped" or (arm == "mixed" and (block // 2) % 2 == 1)
        for action in rng.sample(GOALS, len(GOALS)):
            target = {"a": "b", "b": "a", "wait": "wait"}[action] if swap else action
            training.append(recall.make_episode(motors[action], pair[target]))
    designed = list(product(SCENES, GOALS))
    job = {
        "seed": seed,
        "learning": arm != "frozen",
        "trace_enabled": arm != "trace_off",
        "motor_groups": {action: motors[action] for action in "ab"},
        "episodes": [
            {k: v for k, v in row.items() if k != "interrupt_copy"} for row in training
        ],
        "probes": [
            {"pulses": inputs[scene][goal], "feedback_us": recall.WINDOW}
            for scene, goal in designed
        ],
    }
    if panel.timing:
        job["collapsed_delays"] = arm == "collapsed"
    if arm == "random":
        rng = Random(seed ^ 0x7B2B4CE0)
        answer = {
            "before": [{"choice": "abstain"} for _ in designed],
            "after": [{"choice": rng.choice("ab")} for _ in designed],
        }
    else:
        answer, cost = execute(job, 120, panel.binary)
        require(answer is not None, f"native goal learner failed {case}: {cost}")
    previews = {}
    for phase in ("before", "after"):
        trials = []
        for (scene, goal), result in zip(designed, answer[phase], strict=True):
            require(
                result["choice"] in {"a", "b", "abstain"},
                "unsupported native motor decision",
            )
            trials.append({"scene": scene, "goal": goal, "motor": result["choice"]})
        previews[phase] = trials
    return {
        "seed": seed,
        "arm": arm,
        "native": runner.digest(answer),
        "job": runner.digest(job),
        **previews,
    }


def physical(folder, scene, target_images, predictions, prefix=""):
    folder.mkdir(mode=0o700)
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    tile, _ = capture.SCENES[scene]
    rows = []
    with guest(folder, None, desktop.ORIGIN) as vm:
        capture.place(vm, tile)
        require(
            vm.act("click", "goal-setup")["event"] == {"click": scene, "used": True},
            "wrong goal scene",
        )
        capture.place(vm, capture.ERASE)
        capture.erase(vm, used=False)
        for action in prefix:
            capture.key(vm, action)
        before = capture.Image.save(frames, capture.stable(vm))
        require(
            before.key == target_images["before"],
            "fresh VM did not reproduce target start state",
        )
        tasks = [
            (state["seed"], state["arm"], r)
            for state in predictions
            for r in state["after"]
            if r["scene"] == scene
        ]
        Random(capture.SCENES[scene][1] ^ 0x48329C55).shuffle(tasks)
        for seed, arm, offer in tasks:
            action = offer["motor"] if offer["motor"] != "abstain" else "wait"
            start = monotonic()
            event = capture.key(vm, action)
            after = capture.Image.save(frames, desktop.next_picture(vm, start))
            require(
                after.key == target_images["targets"][action],
                "physical response does not match reference",
            )
            if action != "wait":
                capture.erase(vm)
            restored = capture.Image.save(frames, desktop.next_picture(vm, monotonic()))
            require(
                restored.content == before.content,
                "could not restore the common visible start",
            )
            rows.append(
                {
                    "seed": seed,
                    "arm": arm,
                    "goal": offer["goal"],
                    "motor": offer["motor"],
                    "action": action,
                    "event": event,
                    "before": before.key,
                    "after": after.key,
                    "target": target_images["targets"][offer["goal"]],
                    "restored": restored.key,
                }
            )
    outcome = {"scene": scene, "rows": rows}
    runner.save(folder / "observations.json", outcome)
    return outcome


def summarize(bundle, panel=STANDARD):
    expected_cases = list(product(panel.seeds, panel.arms))
    predictions = bundle["decisions"]
    require(
        [(r["seed"], r["arm"]) for r in predictions] == expected_cases,
        "incomplete native choice panel",
    )
    native_choices = {}
    before = Counter()
    for outcome in predictions:
        for phase in ("before", "after"):
            traces = outcome[phase]
            require(
                [(t["scene"], t["goal"]) for t in traces]
                == list(product(SCENES, GOALS)),
                "invalid goal panel",
            )
            for trace in traces:
                if phase == "after":
                    native_choices[
                        trace["scene"], outcome["seed"], outcome["arm"], trace["goal"]
                    ] = trace["motor"]
                else:
                    before[outcome["arm"]] += (
                        trace["goal"] in "ab" and trace["motor"] == trace["goal"]
                    )
    totals = {arm: Counter() for arm in panel.arms}
    require(
        tuple(r["scene"] for r in bundle["physical"]) == SCENES,
        "missing physical guests",
    )
    for run in bundle["physical"]:
        scene = run["scene"]
        seen = set()
        for row in run["rows"]:
            key = (scene, row["seed"], row["arm"], row["goal"])
            require(
                key not in seen and native_choices.get(key) == row["motor"],
                "physical act differs from native choice",
            )
            seen.add(key)
            act = "wait" if row["motor"] == "abstain" else row["motor"]
            expected = bundle["reference"][scene]
            require(
                row["action"] == act
                and row["event"] == ({} if act == "wait" else {"key": act}),
                "HID event differs",
            )
            require(
                row["before"] == row["restored"] == expected["before"],
                "physical reset differs",
            )
            require(
                row["after"] == expected["targets"][act]
                and row["target"] == expected["targets"][row["goal"]],
                "physical/desired image differs from reference",
            )
            arm = totals[row["arm"]]
            arm["trials"] += 1
            success = row["after"] == row["target"]
            if row["goal"] == "wait":
                arm["wait_correct"] += success
            else:
                arm["key_correct"] += success
                opposite = {"a": "b", "b": "a"}[row["goal"]]
                arm["opposite"] += row["after"] == expected["targets"][opposite]
                arm["abstain"] += act == "wait"
        require(
            seen == {case for case in native_choices if case[0] == scene},
            "missing physical case",
        )
    summary = [
        {"arm": arm, "before_keys_correct": before[arm], **totals[arm]}
        for arm in panel.arms
    ]
    goal = totals["paired"]
    controls = ("frozen", "trace_off", "mixed")
    if "collapsed" in totals:
        controls = (*controls, "collapsed")
    gate = {
        "correct": goal["key_correct"],
        "trials": 16,
        "wait_correct": goal["wait_correct"],
        "random_correct": totals["random"]["key_correct"],
        "passed": (
            goal["key_correct"] >= 12
            and goal["key_correct"] - totals["random"]["key_correct"] >= 6
            and goal["wait_correct"] >= 7
            and before["paired"] <= 2
            and all(totals[a]["key_correct"] <= 2 for a in controls)
        ),
    }
    if "swapped" in totals:
        gate["swapped_opposite"] = totals["swapped"]["opposite"]
    return summary, gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "verify", "native-replay"))
    parser.add_argument("--private", type=Path)
    parser.add_argument(
        "--timing",
        action="store_true",
        help="test equal-dose goal codes at nonempty prefixes",
    )
    args = parser.parse_args()
    panel = TIMING if args.timing else STANDARD
    root = args.private.resolve() if args.private else None
    archive = panel.results / "observations.json.gz"
    inputs, images = load_views(panel)
    if args.command == "run":
        require(
            root is not None and not panel.results.exists(),
            "fresh private destination required",
        )
        root.mkdir(mode=0o700)
    else:
        published = runner.load(archive)
        require(
            published["reference"] == images
            and published["source"] == runner.digest(inputs),
            "reference changed",
        )
    if args.command != "verify":
        binary = fingerprint(panel.binary)
        with ThreadPoolExecutor(max_workers=4) as pool:
            decisions = list(
                pool.map(
                    lambda case: choices(case, inputs, panel),
                    product(panel.seeds, panel.arms),
                )
            )
        require(
            fingerprint(panel.binary) == binary, "planner changed during the experiment"
        )
    if args.command == "run":
        runner.save(root / "decisions.json", decisions)
        with ProcessPoolExecutor(
            max_workers=2, mp_context=get_context("spawn")
        ) as pool:
            jobs = [
                pool.submit(
                    physical, root / scene, scene, images[scene], decisions, prefix
                )
                for scene, prefix in zip(SCENES, panel.probe_prefixes, strict=True)
            ]
            actual = [job.result() for job in jobs]
        bundle = {
            "decisions": decisions,
            "physical": actual,
            "reference": images,
            "source": runner.digest(inputs),
            "binary": binary,
        }
        panel.results.mkdir()
        runner.save(archive, bundle)
    else:
        bundle = published
        if args.command == "native-replay":
            require(decisions == bundle["decisions"], "native decision replay differs")
    rows, gate = summarize(bundle, panel)
    if root is not None:
        for run in bundle["physical"]:
            frames = {
                row[k] for row in run["rows"] for k in ("before", "after", "restored")
            }
            for frame in sorted(frames):
                desktop.read_rgb(root / run["scene"] / "frames", frame)
    if args.command == "run":
        write(panel.results / "summary.csv", rows)
        runner.save(panel.results / "decision.json", gate)
    else:
        require(
            gate == runner.load(panel.results / "decision.json"),
            "outcome decision differed",
        )
        with TemporaryDirectory() as work:
            computed = Path(work) / "summary.csv"
            write(computed, rows)
            require(
                computed.read_bytes() == (panel.results / "summary.csv").read_bytes(),
                "outcome table differed",
            )
    print(
        sum(len(run["rows"]) for run in bundle["physical"]),
        "physical goal trials:",
        gate,
    )


if __name__ == "__main__":
    main()
