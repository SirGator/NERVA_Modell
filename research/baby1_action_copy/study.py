"""Run and replay the action-copy comparison in fresh isolated Debian guests."""

import argparse
import subprocess
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager, suppress
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import ACTIONS, QEMU, guest, motion, parent_guard, require
from baby1_native.study import STAGES, readout
from context_desktop_loop import study as desktop
from ndm_desktop.model import Model, exchange
from ndm_desktop.vm import ISO
from neural_scaling import runner
from selectivity.tables import write

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
SEEDS = (91001, 91002, 91003)
CONTEXTS = tuple(desktop.CONTEXTS)
STEPS = 48
RESTART = 24
ARMS = {
    "baseline": ("joint", None),
    "no-copy": ("joint", "off"),
    "immediate": ("joint", "immediate"),
    "delayed": ("joint", "delayed"),
    "frozen": ("frozen", "immediate"),
    "random": ("random", "immediate"),
}
COMPARISONS = ("no-copy", "delayed", "frozen", "random", "baseline")
COPY_ONSET_US = {"off": None, "immediate": 250, "delayed": 10_250}


def binary(arm):
    example = "baby1_native" if arm == "baseline" else "baby1_copy"
    return LAB / "target/release/examples" / example


class ActionCopyModel(Model):
    def acknowledge(self, response):
        if response["action"] != "wait":
            receipt = exchange(
                self.proc,
                {"ack": {"step": response["step"], "action": response["action"]}},
            )
            require(receipt.get("acknowledged") is True, "missing actuator receipt")
            return receipt
        return None


@contextmanager
def organism(folder, seed, arm, resume=None):
    mode, policy = ARMS[arm]
    command = [binary(arm), "--stream", str(seed), str(desktop.SENSOR), mode]
    if policy is not None:
        command.extend(("--action-copy", policy))
    if resume is not None:
        command = [binary(arm), "--resume", resume]
    folder.mkdir(mode=0o700)
    with (
        TemporaryDirectory(prefix="baby1-copy-", dir="/tmp") as work,
        (folder / "model.log").open("wb") as err,
    ):
        proc = subprocess.Popen(
            command,
            cwd=work,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=err,
            start_new_session=True,
            preexec_fn=parent_guard,  # noqa: PLW1509 - workers are fresh single-threaded processes
            env={"LANG": "C.UTF-8", "PATH": "/usr/bin:/bin"},
        )
        try:
            cls = Model if policy is None else ActionCopyModel
            model = cls(proc, Path(work) / "screen.rgb")
            if resume is not None:
                require(
                    model.save(Path(work) / "back.ndm") == fingerprint(resume),
                    "restore",
                )
            yield model
        finally:
            with suppress(BrokenPipeError):
                proc.stdin.close()
            try:
                status = proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
            finally:
                proc.stdout.close()
        require(status == 0, f"model exited with {status}")


def acknowledge(model, response):
    return model.acknowledge(response) if isinstance(model, ActionCopyModel) else None


def branch_read(folder, seeds_and_arm, state, frames, before, after):
    results = {}
    for label, digest in (("same", before), ("actual", after)):
        with organism(folder / label, *seeds_and_arm, resume=state) as model:
            results[label] = model.step(desktop.read_rgb(frames, digest))
    return results


def collect(folder, seed, context, arm):
    start = time.monotonic()
    frames = folder / "frames"
    frames.mkdir(parents=True, mode=0o700)
    mid, last, fork = (folder / f"{item}.ndm" for item in ("mid", "last", "fork"))
    rows = []
    branch = None
    with guest(folder, None, desktop.ORIGIN) as vm:
        cold, screen = desktop.start_scene(vm, context)
        cold = desktop.keep_rgb(frames, cold)
        initial = current = desktop.keep_rgb(frames, screen)
        for segment, bounds in enumerate(((1, RESTART + 1), (RESTART + 1, STEPS + 1))):
            with organism(
                folder / f"live-{segment}", seed, arm, mid if segment else None
            ) as model:
                for step in range(*bounds):
                    tick = time.monotonic()
                    proposal = model.step(screen)
                    require(proposal["step"] == step, "model clock")
                    action = proposal["action"]
                    effect = vm.act(action, "model")
                    receipt = acknowledge(model, proposal)
                    screen = desktop.next_picture(vm, tick)
                    after = desktop.keep_rgb(frames, screen)
                    rows.append(
                        {
                            "before": current,
                            "after": after,
                            "result": proposal,
                            "receipt": receipt,
                            **effect,
                        }
                    )
                    if (
                        branch is None
                        and 8 <= step < STEPS
                        and after != current
                        and action != "wait"
                    ):
                        branch = {"step": step, "state": model.save(fork)}
                    current = after
                if segment == 0:
                    restart = model.save(mid)
                else:
                    final = model.save(last)
            require(
                desktop.stable(vm) == screen,
                "guest changed outside its recorded action",
            )
    if branch:
        row = rows[branch["step"] - 1]
        branch.update(
            branch_read(folder, (seed, arm), fork, frames, row["before"], row["after"])
        )
    result = {
        "seed": seed,
        "context": context,
        "arm": arm,
        "cold": cold,
        "initial": initial,
        "restart": restart,
        "final": final,
        "branch": branch,
        "rows": rows,
        "wall_ms": round(1000 * (time.monotonic() - start)),
    }
    runner.save(folder / "evidence.json.gz", result)
    return seed, context, arm


def design():
    return list(product(SEEDS, CONTEXTS, ARMS))


def manifest():
    paths = (
        "baby1_action_copy/PLAN.md",
        "baby1_action_copy/study.py",
        "examples/baby1_native.rs",
        "examples/baby1_copy.rs",
        "baby1_copy/native.rs",
        "context_desktop_loop/study.py",
        "baby0/boot.sh",
        "baby0/guest.py",
        "baby0/vm.py",
        "ndm_desktop/model.py",
        "activity_regulation/circuit.rs",
        "relay_transfer/circuit.rs",
        "sensor_adaptation/receptors.rs",
        "Cargo.toml",
        "Cargo.lock",
    )
    return {
        "sources": {p: fingerprint(LAB / p) for p in paths},
        "commits": {
            repo: subprocess.check_output(
                ["git", "-C", str(LAB.parent.parent / repo), "rev-parse", "HEAD"],
                text=True,
            ).strip()
            for repo in ("NERVA", "NERVA_Modell")
        },
        "environment": {
            "binary": fingerprint(binary("baseline")),
            "qemu": fingerprint(QEMU),
            "iso": ISO,
            "guest": fingerprint(LAB / "baby0/guest.py"),
            "boot": fingerprint(LAB / "baby0/boot.sh"),
        },
        "copy_binary": fingerprint(binary("immediate")),
        "design": design(),
        "dimensions": [1280, 800],
        "sim_step_us": 24_000,
        "ticks": STEPS,
        "restart": RESTART,
        "interval_ms": round(desktop.INTERVAL * 1000),
    }


def run(root, workers):
    root.mkdir(mode=0o700)
    runner.save(root / "manifest.json", manifest())
    failed = {}
    with ProcessPoolExecutor(
        max_workers=workers, mp_context=get_context("spawn")
    ) as pool:
        jobs = {
            pool.submit(collect, root / desktop.name(*case), *case): case
            for case in design()
        }
        for job in as_completed(jobs):
            try:
                print(*job.result(), f"{STEPS} live steps", flush=True)
            except Exception as error:  # noqa: BLE001 - preserve every failed trial for audit
                label = desktop.name(*jobs[job])
                failed[label] = f"{type(error).__name__}: {error}"
                print(label, str(error), flush=True)
    runner.save(root / "failures.json", failed)
    require(
        not failed, f"{len(failed)} guest sessions failed; see {root / 'failures.json'}"
    )


def summarize(records, expected=None):
    expected = design() if expected is None else expected
    require(
        [(r["seed"], r["context"], r["arm"]) for r in records] == expected, "design"
    )
    require(len({record["cold"] for record in records}) == 1, "cold boot diverged")
    initial = {}
    anatomy = {}
    sessions = []
    for record in records:
        seed, context, arm = (record[k] for k in ("seed", "context", "arm"))
        mode, policy = ARMS[arm]
        current = record["initial"]
        require(
            initial.setdefault(context, current) == current != record["cold"],
            "initial RGB",
        )
        require(len(record["rows"]) == STEPS, "incomplete session")
        xy, previous = desktop.ORIGIN, None
        outputs, visible, counts, spikes = Counter(), set(), Counter(), Counter()
        first_change = None
        for tick, row in enumerate(record["rows"], 1):
            frame = row["result"]
            require(
                row["before"] == current
                and frame["step"] == tick
                and frame["mode"] == mode,
                "interrupted action/image chain",
            )
            nodes = tuple(frame[k] for k in ("cells", "edges", "topology"))
            key = (seed, policy is None)
            require(
                anatomy.setdefault(key, nodes) == nodes,
                "anatomy differs between matched arms",
            )
            action = frame["action"]
            require(
                action in ACTIONS and readout(frame) == frame["native"], "motor readout"
            )
            require(mode == "random" or action == frame["native"], "changed action")
            require(mode == "joint" or frame["changes"] == 0, "frozen synapses changed")
            if policy is not None:
                copy = frame["copy"]
                acknowledged = previous not in {None, "wait"}
                onset = COPY_ONSET_US[policy] if acknowledged else None
                require(
                    (
                        copy["mode"],
                        copy["ack_step"],
                        copy["action"],
                        copy["scheduled_us"],
                    )
                    == (
                        policy,
                        tick - 1 if acknowledged else None,
                        previous if acknowledged else None,
                        onset,
                    ),
                    "copied wrong actuator or frame",
                )
                require(
                    len(copy["spikes"]) == (4 if onset is not None else 0)
                    and all(t == onset for t, _ in copy["spikes"])
                    and len({address for _, address in copy["spikes"]})
                    == len(copy["spikes"]),
                    "copy spikes do not match the confirmed stimulus",
                )
                require(
                    mode == "joint" or copy["changes"] == 0,
                    "frozen copy weights changed",
                )
                counts["copy_windows"] += onset is not None
                counts["copy_spikes"] += len(copy["spikes"])
                counts["effect_spikes"] += copy["effect_spikes"]
                counts["copy_weight_changes"] += copy["changes"]
                counts["feedback_arrivals"] += copy["feedback_arrivals"]
            receipt = row["receipt"]
            require(
                bool(receipt and receipt.get("acknowledged"))
                == (policy is not None and action != "wait"),
                "physical acknowledgement",
            )
            xy, clipped, blocked = motion(xy, action)
            require(
                (list(xy), clipped, blocked)
                == (row["xy"], row["clipped"], row["blocked"]),
                "pointer trajectory",
            )
            event = row["event"]
            if action == "click":
                require(
                    event.get("click") in desktop.FUNCTIONS
                    and type(event.get("used")) is bool,
                    "invalid tile event",
                )
                if event["used"]:
                    visible.add(event["click"])
            elif action in {"a", "b"}:
                require(event == {"key": action}, "missing key event")
            else:
                require(not event, "unsolicited event")
            changed = row["after"] != current
            effective = changed and (action in {"a", "b"} or event.get("used", False))
            counts["visible"] += changed
            counts["effects"] += effective
            counts["wait"] += action == "wait"
            counts["blocked"] += blocked
            counts["all_quorums"] += all(q is not None for q in frame["quorum_us"])
            counts["repeated_effective"] += effective and previous == action
            counts["repeated_ineffective"] += (
                not changed and action != "wait" and previous == action
            )
            counts["weight_changes"] += frame["changes"]
            counts["acknowledged"] += receipt is not None
            for stage, number in zip(STAGES, frame["spikes"], strict=True):
                spikes[stage] += number
            if (
                first_change is None
                and 8 <= tick < STEPS
                and changed
                and action != "wait"
            ):
                first_change = tick
            outputs[action] += 1
            current, previous = row["after"], action
        fork = record["branch"]
        require((fork and fork["step"]) == first_change, "fork selection")
        if fork:
            require(
                fork["actual"] == record["rows"][first_change]["result"],
                "fork diverged from live",
            )
        sessions.append(
            {
                "seed": seed,
                "context": context,
                "arm": arm,
                "steps": STEPS,
                **counts,
                "distinct_tiles": len(visible),
                "distinct_actions": len(outputs.keys() - {"wait"}),
                "cells": nodes[0],
                "edges": nodes[1],
                "fork": first_change,
                "fork_action": None
                if not fork
                else fork["same"]["action"] != fork["actual"]["action"],
                **{f"{s}_spikes": spikes[s] for s in STAGES},
                **{f"actions_{a}": outputs[a] for a in ACTIONS},
                "wall_ms": record["wall_ms"],
            }
        )
    require(len(set(initial.values())) == len(initial), "contexts have equal RGB")
    return sessions


def effects(sessions):
    paired = {(r["seed"], r["context"], r["arm"]): r for r in sessions}
    comparisons = []
    for arm in COMPARISONS:
        pairs = [
            (paired[s, c, "immediate"], paired[s, c, arm])
            for s, c in product(SEEDS, CONTEXTS)
        ]
        nslots = sum(candidate["steps"] for candidate, _ in pairs)
        comparisons.append(
            {
                "against": arm,
                "sessions": len(pairs),
                "effect_wins": sum(a["effects"] > b["effects"] for a, b in pairs),
                "effect_difference": sum(a["effects"] - b["effects"] for a, b in pairs),
                "repeat_reduction_pp": round(
                    100
                    * sum(
                        b["repeated_ineffective"] - a["repeated_ineffective"]
                        for a, b in pairs
                    )
                    / nslots,
                    4,
                ),
                "wait_increase_pp": round(
                    100 * sum(a["wait"] - b["wait"] for a, b in pairs) / nslots, 4
                ),
            }
        )
    return comparisons


def decision(comparisons):
    no_copy = comparisons[0]
    wins = all(item["effect_wins"] >= 4 for item in comparisons[:-1])
    less_repetition = no_copy["repeat_reduction_pp"] >= 10
    no_excess_wait = no_copy["wait_increase_pp"] <= 10
    return {
        "effect_wins": wins,
        "repeat_reduction": less_repetition,
        "wait_limit": no_excess_wait,
        "screen_passed": wins and less_repetition and no_excess_wait,
    }


def replay(private, records):
    with TemporaryDirectory(prefix="baby1-copy-replay-") as temp:
        root = Path(temp)
        for record in records:
            seed, context, arm = (record[key] for key in ("seed", "context", "arm"))
            label = desktop.name(seed, context, arm)
            frames = private / label / "frames"
            folder = root / label
            folder.mkdir(mode=0o700)
            mid = folder / "mid.ndm"
            branch_state = folder / "branch.ndm"
            for segment, (start, end) in enumerate(((0, RESTART), (RESTART, STEPS))):
                with organism(
                    folder / f"replay-{segment}", seed, arm, mid if segment else None
                ) as model:
                    for index in range(start, end):
                        row = record["rows"][index]
                        output = model.step(desktop.read_rgb(frames, row["before"]))
                        require(output == row["result"], f"{label}, step {index + 1}")
                        require(
                            acknowledge(model, output) == row["receipt"],
                            "replay actuator receipt",
                        )
                        if record["branch"] and index + 1 == record["branch"]["step"]:
                            require(
                                model.save(branch_state) == record["branch"]["state"],
                                "fork checkpoint",
                            )
                    observed = model.save(mid if segment == 0 else folder / "last.ndm")
                    require(
                        observed == record["restart" if segment == 0 else "final"],
                        "replay checkpoint",
                    )
            if fork := record["branch"]:
                row = record["rows"][fork["step"] - 1]
                got = branch_read(
                    folder,
                    (seed, arm),
                    branch_state,
                    frames,
                    row["before"],
                    row["after"],
                )
                require(all(got[key] == fork[key] for key in got), "replay RGB fork")


def export(private, out):
    source = runner.load(private / "manifest.json")
    require(
        not runner.load(private / "failures.json"), "campaign contains failed trials"
    )
    records = [
        runner.load(private / desktop.name(*case) / "evidence.json.gz")
        for case in design()
    ]
    summaries = summarize(records)
    out.mkdir(parents=True)
    runner.save(out / "observations.json.gz", {"manifest": source, "records": records})
    write(out / "sessions.csv", summaries)
    comparisons = effects(summaries)
    write(out / "effects.csv", comparisons)
    runner.save(out / "decision.json", decision(comparisons))


def verify(out, private):
    bundle = runner.load(out / "observations.json.gz")
    records = bundle["records"]
    summaries = summarize(records)
    comparisons = effects(summaries)
    require(
        decision(comparisons) == runner.load(out / "decision.json"),
        "screening decision",
    )
    with TemporaryDirectory() as temp:
        for name, rows in (
            ("sessions.csv", summaries),
            ("effects.csv", comparisons),
        ):
            generated = Path(temp) / name
            write(generated, rows)
            require(generated.read_bytes() == (out / name).read_bytes(), name)
    if private:
        live = manifest()
        require(
            all(
                bundle["manifest"][k] == live[k] for k in ("environment", "copy_binary")
            ),
            "binaries or guest changed",
        )
        replay(private, records)
    print(
        len(records),
        "sessions verified",
        "with native RGB replay" if private else "from archive",
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest="command", required=True)
    run_cli = subs.add_parser("run")
    run_cli.add_argument("root", type=Path)
    run_cli.add_argument("--workers", type=int, default=3, choices=range(1, 4))
    export_cli = subs.add_parser("export")
    export_cli.add_argument("root", type=Path)
    export_cli.add_argument("out", type=Path)
    verify_cli = subs.add_parser("verify")
    verify_cli.add_argument("out", type=Path)
    verify_cli.add_argument("--private", type=Path)
    args = cli.parse_args()
    if args.command == "run":
        run(args.root.resolve(), args.workers)
    elif args.command == "export":
        export(args.root, args.out)
    else:
        verify(args.out, args.private)


if __name__ == "__main__":
    main()
