"""Reproduce an isolated RGB-to-action-to-RGB desktop loop."""

import argparse
import gzip
import subprocess
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import environment, fingerprint, organism
from baby0.vm import ACTIONS, DIRECTIONS, FUNCTIONS, guest, motion, require
from ndm_desktop.model import digest
from neural_scaling import runner
from selectivity.tables import write
from sensor_adaptation.capture import place, stable

HERE = Path(__file__).resolve().parent
SEEDS = (90501, 90502)
SENSOR = 9050
ARMS = ("joint", "frozen", "random")
CONTEXTS = {"color": (190, 194), "shape": (790, 194)}
ORIGIN = (640, 400)
STEPS = 96
RESTART = STEPS // 2
INTERVAL = 0.100


def cases():
    return product(SEEDS, CONTEXTS, ARMS)


def name(seed, context, arm):
    return f"{seed}-{context}-{arm}"


def model_config(seed, arm):
    return {"seed": seed, "sensor": SENSOR, "arm": arm}


def keep_rgb(folder, frame):
    key = digest(frame)
    target = folder / (key + ".rgb.gz")
    if not target.exists():
        target.write_bytes(gzip.compress(frame, compresslevel=1, mtime=0))
    return key


def read_rgb(folder, key):
    require(len(key) == 64 and set(key) <= set("0123456789abcdef"), "invalid RGB hash")
    frame = gzip.decompress((folder / (key + ".rgb.gz")).read_bytes())
    require(digest(frame) == key and len(frame) == 1280 * 800 * 3, "RGB integrity")
    return frame


def next_picture(vm, start):
    time.sleep(max(0.012, start + INTERVAL - time.monotonic() - 0.034))
    screen = vm.read()
    for _ in range(10):
        time.sleep(0.020)
        candidate = vm.read()
        if screen == candidate:
            return screen
        screen = candidate
    raise RuntimeError("no repeatable post-action image")


def start_scene(vm, kind):
    place(vm, ORIGIN)
    cold = stable(vm)
    require(vm.act("wait", "setup")["event"] == {}, "wait emitted a guest event")
    require(stable(vm) == cold, "desktop changed during wait control")
    place(vm, CONTEXTS[kind])
    require(
        vm.act("click", "setup")["event"] == {"click": kind, "used": True},
        "context click unacknowledged",
    )
    place(vm, ORIGIN)
    ready = stable(vm)
    require(ready != cold, "context click did not change RGB")
    return cold, ready


def collect(folder, seed, context, arm):
    frame_dir = folder / "frames"
    frame_dir.mkdir(parents=True, mode=0o700)
    cfg = model_config(seed, arm)
    restart_file = folder / "restart.ndm"
    branch_file = folder / "branch.ndm"
    rows = []
    branch = None
    started = time.monotonic()
    with guest(folder, None, ORIGIN) as vm:
        cold, screen = start_scene(vm, context)
        cold_code = keep_rgb(frame_dir, cold)
        initial = keep_rgb(frame_dir, screen)
        current = initial
        for segment in (0, 1):
            run = folder / f"model-{segment}"
            run.mkdir()
            with organism(run, cfg, restart_file if segment else None) as model:
                for step in range(segment * RESTART + 1, (segment + 1) * RESTART + 1):
                    begin = time.monotonic()
                    result = model.step(screen)
                    require(
                        result["step"] == step and result["mode"] == arm, "model clock"
                    )
                    action = result["action"]
                    impact = vm.act(action, "model")
                    screen = next_picture(vm, begin)
                    after = keep_rgb(frame_dir, screen)
                    event = {
                        k: v
                        for k, v in impact["event"].items()
                        if k in {"click", "used", "key"}
                    }
                    rows.append(
                        {
                            "before": current,
                            "after": after,
                            "event": event,
                            "xy": list(impact["xy"]),
                            "clipped": impact["clipped"],
                            "blocked": impact["blocked"],
                            "result": result,
                        },
                    )
                    if (
                        branch is None
                        and step >= 12
                        and action != "wait"
                        and after != current
                    ):
                        branch = {"step": step, "state": model.save(branch_file)}
                    current = after
                if segment == 0:
                    restart = model.save(restart_file)
                else:
                    final = model.save(folder / "final.ndm")
            require(stable(vm) == screen, "guest did not settle on the journaled frame")
    if branch is not None:
        row = rows[branch["step"] - 1]
        for outcome, key in (("live", "after"), ("previous", "before")):
            fork = folder / outcome
            fork.mkdir()
            with organism(fork, cfg, branch_file) as model:
                branch[outcome] = model.step(read_rgb(frame_dir, row[key]))
    last = round(1000 * (time.monotonic() - started))
    record = {
        "seed": seed,
        "sensor": SENSOR,
        "context": context,
        "arm": arm,
        "cold": cold_code,
        "initial": initial,
        "restart": restart,
        "final": final,
        "trial_ms": last,
        "rows": rows,
        "branch": branch,
    }
    runner.save(folder / "evidence.json.gz", record)
    print(seed, context, arm, f"{STEPS} live steps", flush=True)


def metadata():
    files = (
        HERE / "PLAN.md",
        Path(__file__),
        HERE.parent / "examples/ndm2.rs",
        HERE.parent / "examples/ndm2/live.rs",
        HERE.parent / "baby0/vm.py",
        HERE.parent / "baby0/state.py",
    )
    return {
        "commits": {
            key: subprocess.check_output(
                ["git", "-C", str(HERE.parents[2] / key), "rev-parse", "HEAD"],
                text=True,
            ).strip()
            for key in ("NERVA", "NERVA_Modell")
        },
        "environment": environment(),
        "source": {str(p.relative_to(HERE.parent)): fingerprint(p) for p in files},
        "dimensions": [1280, 800],
        "interval_ms": round(INTERVAL * 1000),
        "seeds": SEEDS,
        "contexts": CONTEXTS,
        "arms": ARMS,
        "steps": STEPS,
        "restart_step": RESTART,
    }


def validate(records):
    require(
        [(r["seed"], r["context"], r["arm"]) for r in records] == list(cases()),
        "incomplete design",
    )
    require(len({r["cold"] for r in records}) == 1, "unequal cold-boot RGB")
    starts = {c: {r["initial"] for r in records if r["context"] == c} for c in CONTEXTS}
    require(all(len(s) == 1 for s in starts.values()), "unequal paired initial RGB")
    require(len(set.union(*starts.values())) == len(starts), "contexts visually equal")
    table = []
    for r in records:
        require(
            r["sensor"] == SENSOR and len(r["rows"]) == STEPS, "incomplete step set"
        )
        require(r["initial"] != r["cold"], "context failed to change image")
        xy, current = ORIGIN, r["initial"]
        counts = Counter()
        unique_tiles = set()
        candidates = []
        for step, row in enumerate(r["rows"], 1):
            t = row["result"]
            require(t["step"] == step and t["mode"] == r["arm"], "clock")
            require(row["before"] == current, "interrupted chain")
            action = t["action"]
            require(action in ACTIONS, "invalid actuator")
            xy, clipped, blocked = motion(xy, action)
            require(
                (list(xy), clipped, blocked)
                == (row["xy"], row["clipped"], row["blocked"]),
                "inconsistent pointer",
            )
            e = row["event"]
            if action == "click":
                require(
                    set(e) == {"click", "used"} and e["click"] in FUNCTIONS, "click"
                )
                require(type(e["used"]) is bool, "click result")
                if e["used"]:
                    unique_tiles.add(e["click"])
                    counts["used"] += 1
            elif action in {"a", "b"}:
                require(e == {"key": action}, "key")
            else:
                require(e == {}, "unexpected event")
            if r["arm"] != "joint":
                require(
                    t["changes"] == t["growth"] == 0 and not any(t["fields"]),
                    "frozen state changed",
                )
            changed = row["after"] != current
            if step >= 12 and action != "wait" and changed:
                candidates.append(step)
            current = row["after"]
            counts[action] += 1
            counts["blocked"] += blocked
            counts["visible"] += changed
            counts["wait_changes"] += changed and action == "wait"
            counts["delivered"] += bool(e)
            counts["changes"] += t["changes"]
        branch = r["branch"]
        require(
            (branch is None and not candidates)
            or (branch is not None and branch["step"] == candidates[0]),
            "wrong image intervention",
        )
        if branch:
            require(
                all(
                    branch[k]["step"] == branch["step"] + 1
                    for k in ("live", "previous")
                ),
                "image intervention clock",
            )
            if branch["step"] < STEPS:
                require(
                    branch["live"] == r["rows"][branch["step"]]["result"],
                    "live fork differs",
                )
        table.append(
            dict(
                seed=r["seed"],
                context=r["context"],
                arm=r["arm"],
                ticks=STEPS,
                visible=counts["visible"],
                delivered=counts["delivered"],
                used=counts["used"],
                distinct_tiles=len(unique_tiles),
                movements=sum(counts[k] for k in DIRECTIONS),
                blocked=counts["blocked"],
                wait_changes=counts["wait_changes"],
                changes=counts["changes"],
                fields=sum(r["rows"][-1]["result"]["fields"]),
                **{k: counts[k] for k in ACTIONS},
                intervention_step=branch and branch["step"],
                spike_effect=branch
                and branch["live"]["hash"] != branch["previous"]["hash"],
                action_effect=branch
                and branch["live"]["action"] != branch["previous"]["action"],
            ),
        )
    return table


def collect_campaign(root, workers):
    root = root.resolve()
    root.mkdir(mode=0o700)
    runner.save(root / "manifest.json", metadata())
    with ProcessPoolExecutor(
        max_workers=workers, mp_context=get_context("spawn")
    ) as pool:
        jobs = [
            pool.submit(collect, root / name(s, c, a), s, c, a) for s, c, a in cases()
        ]
        for job in jobs:
            job.result()


def export(root, out):
    manifest = runner.load(root / "manifest.json")
    require(manifest["environment"] == environment(), "model or guest changed")
    records = [
        runner.load(root / name(s, c, a) / "evidence.json.gz") for s, c, a in cases()
    ]
    table = validate(records)
    out.mkdir(exist_ok=False, parents=True)
    runner.save(
        out / "observations.json.gz", {"manifest": manifest, "records": records}
    )
    write(out / "sessions.csv", table)
    print(len(table), "fresh resets and live closed loops validated")


def verify(out, private=None):
    bundle = runner.load(out / "observations.json.gz")
    table = validate(bundle["records"])
    with TemporaryDirectory() as arbitrary:
        tmp = Path(arbitrary)
        write(tmp / "sessions.csv", table)
        require(
            (out / "sessions.csv").read_bytes() == (tmp / "sessions.csv").read_bytes(),
            "wrong summary",
        )
        if private:
            require(
                bundle["manifest"]["environment"] == environment(),
                "changed model or guest",
            )
            for rec in bundle["records"]:
                source = private / name(rec["seed"], rec["context"], rec["arm"])
                cfg = model_config(rec["seed"], rec["arm"])
                run = tmp / source.name
                run.mkdir()
                with organism(run, cfg, None) as model:
                    for step, row in enumerate(rec["rows"], 1):
                        image = read_rgb(source / "frames", row["before"])
                        require(
                            model.step(image) == row["result"], "native replay changed"
                        )
                        if step == RESTART:
                            require(
                                model.save(run / "restart.ndm") == rec["restart"],
                                "restart digest",
                            )
                    require(
                        model.save(run / "final.ndm") == rec["final"], "final digest"
                    )
    if private:
        print(len(table), "exact native replays without restarting the VM")
    else:
        print(len(table), "archived closed loops validated")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    run = subs.add_parser("run")
    run.add_argument("root", type=Path)
    run.add_argument("--workers", type=int, choices=range(1, 4), default=3)
    publish = subs.add_parser("export")
    publish.add_argument("private", type=Path)
    publish.add_argument("out", type=Path)
    audit = subs.add_parser("verify")
    audit.add_argument("out", type=Path)
    audit.add_argument("--private", type=Path)
    args = parser.parse_args()
    if args.command == "run":
        collect_campaign(args.root, args.workers)
    elif args.command == "export":
        export(args.private, args.out)
    else:
        verify(args.out, args.private)


if __name__ == "__main__":
    main()
