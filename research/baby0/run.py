"""A single continuing Baby-0 session, one neural tick per physical frame."""

import argparse
import gzip
import json
import os
import signal
import sys
import time
from collections import Counter
from pathlib import Path

from ndm_desktop.model import digest

from .control import Operator
from .state import Journal, atomic, checkpoint, detach, environment, load, locked, organism, verify
from .vm import ACTIONS, FUNCTIONS, guest, require

MODES = ("joint", "frozen", "random", "base", "adapt", "blind")
MAX_STEPS = 864000


def record_use(state, impact):
    e = impact["event"]
    new = None
    if e.get("used"):
        label = e["click"]
        bit = 1 << FUNCTIONS.index(label)
        if not state["seen"] & bit:
            new = label
        state["seen"] |= bit
        state["uses"][label] = state["uses"].get(label, 0) + 1
    return new


def publish(folder, state, log, raw, mode):
    # The display reads only this bounded cache and complete journal lines.
    current = digest(raw)
    atomic(folder / "latest.rgb.gz", gzip.compress(raw, compresslevel=1, mtime=0))
    atomic(folder / "progress.json", dict(state, after=current, mode=mode, us=log.us()))


def play(cfg, args, folder, vm, model, log, state):
    screen = vm.read()
    key = digest(screen)
    require(not state.get("after") or state["after"] == key, "display mismatch after restore")
    operator = Operator(folder, args.batch)

    def stopping(*_):
        operator.stop = True

    signal.signal(signal.SIGTERM, stopping)
    signal.signal(signal.SIGINT, stopping)
    dirty = True
    log.append("start", step=state["step"], resume=args.resume, mode=operator.mode,
               target=args.steps, every=args.every, interval_ms=args.interval_ms, rgb=key)
    publish(folder, state, log, screen, operator.mode)
    print("ready", state["step"], operator.mode, flush=True)
    try:
        while state["step"] < args.steps:
            cmd = operator.poll()
            if cmd is not None:
                if not operator.accept(cmd):
                    operator.reply(state["step"], False)
                    continue
                if cmd in ("run", "pause", "take", "quit"):
                    operator.mode = cmd
                    log.append("control", step=state["step"], state=cmd)
                elif cmd == "save":
                    screen = checkpoint(folder, log, vm, model, state, screen, cfg)
                    key = digest(screen)
                    dirty = False
                else:
                    # Clear the previous motor copy without advancing model time.
                    # Human actions never enter the neural motor command stream.
                    detach(model)
                    if cmd in ACTIONS:
                        impact = vm.act(cmd, "manual")
                        state["xy"] = vm.xy
                    else:
                        vm.send_text(cmd[5:])
                        impact = {"length": len(cmd[5:])}
                    time.sleep(0.10)
                    screen = vm.read()
                    key = digest(screen)
                    state["interventions"] += 1
                    log.append("manual", step=state["step"], applied=cmd if cmd in ACTIONS else "text",
                               detached=True, after=key, **impact)
                    dirty = True
                publish(folder, state, log, screen, operator.mode)
                operator.reply(state["step"], True)
                if operator.mode == "quit":
                    break
            if operator.mode != "run":
                time.sleep(0.05)
                continue
            start = log.us()
            tick = model.step(screen)
            require(tick["step"] == state["step"] + 1 and tick["mode"] == cfg["arm"], "model clock or arm")
            action = tick["action"]
            # This transition is indivisible: operator requests wait for the boundary.
            impact = vm.act(action, "model")
            applied_us = log.us()
            # Require equal successive full frames after the physical response.
            delay = start + args.interval_ms * 1000 - 34000 - applied_us
            time.sleep(max(12500, delay) / 1e6)
            screen = vm.read()
            for reads in range(2, 10):
                time.sleep(0.020)
                sample = vm.read()
                if sample == screen:
                    break
                screen = sample
            else:
                raise RuntimeError("no stable response frame")
            captured = log.us()
            after = digest(screen)
            new = record_use(state, impact)
            state.update(step=tick["step"], xy=vm.xy)
            state["actions"][action] = state["actions"].get(action, 0) + 1
            for field, value in (("blocked", impact["blocked"]), ("changed", key != after),
                                 ("growth", tick["growth"]), ("changes", tick["changes"]),
                                 ("spikes", tick["spikes"])):
                state[field] += int(value)
            log.append("live", start_us=start, applied_us=applied_us, captured_us=captured,
                       step=tick["step"], reads=reads, rgb=key, after=after, changed=key != after, applied=action,
                       result=tick, seen=state["seen"], new=new, **impact)
            key = after
            dirty = True
            if tick["step"] % args.every == 0:
                screen = checkpoint(folder, log, vm, model, state, screen, cfg)
                key = digest(screen)
                dirty = False
                print("checkpoint", tick["step"], key, flush=True)
            if tick["step"] % 10 == 0:
                publish(folder, state, log, screen, operator.mode)
        if dirty:
            screen = checkpoint(folder, log, vm, model, state, screen, cfg)
        publish(folder, state, log, screen, "stop")
        print("stopped", state["step"], flush=True)
    finally:
        operator.close()


def setup(folder, args):
    if args.resume:
        directory, saved = verify(folder)
        cfg = load(folder / "manifest.json")
        require(environment() == cfg["environment"], "different guest, binary or QEMU version")
        for key in ("seed", "sensor", "arm"):
            require(getattr(args, key) in (None, cfg[key]), f"changed {key}")
        require(saved["step"] < args.steps, "target must exceed the checkpoint step")
        return directory, cfg, saved
    cfg = {
        "seed": args.seed if args.seed is not None else 86010,
        "sensor": args.sensor if args.sensor is not None else 8610,
        "arm": args.arm or "joint", "step_us": 100000, "dimensions": [1280, 800],
        "environment": environment(), "functions": FUNCTIONS, "version": 1,
    }
    atomic(folder / "manifest.json", cfg, durable=True)
    return None, cfg, {}


def run(args):
    os.umask(0o077)
    require(args.batch or sys.stdin.isatty(), "use --batch or a local terminal")
    require(0 < args.steps <= MAX_STEPS and 1 <= args.every <= 60000, "invalid target or cadence")
    require(50 <= args.interval_ms <= 5000, "invalid minimum delay")
    folder = args.folder.absolute()
    with locked(folder, args.resume):
        try:
            directory, cfg, saved = setup(folder, args)
            state = {"step": 0, "xy": (640, 400), "seen": 0, "uses": {}, "actions": {},
                     "blocked": 0, "changes": 0, "growth": 0, "spikes": 0, "changed": 0,
                     "interventions": 0}
            if saved:
                state = {k: saved[k] for k in (*state, "slot", "after")}
            path = folder / "journal.jsonl"
            require(not path.is_symlink(), "invalid log path")
            with path.open("r+b" if saved else "x+b") as stream:
                log = Journal(folder, stream, saved)
                with (guest(folder, directory / "vm.bin" if directory else None, state["xy"]) as vm,
                      organism(folder, cfg, directory / "model.ndm" if directory else None) as model):
                    play(cfg, args, folder, vm, model, log, state)
            atomic(folder / "status.json", {"ok": True, "step": state["step"]})
        except BaseException as exc:
            atomic(folder / "status.json", {"ok": False, "reason": type(exc).__name__})
            raise


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--steps", type=int, default=MAX_STEPS, help="absolute end step")
    p.add_argument("--every", type=int, default=6000)
    p.add_argument("--interval-ms", type=int, default=95, help="nominal acquisition interval")
    p.add_argument("--seed", type=int)
    p.add_argument("--sensor", type=int)
    p.add_argument("--arm", choices=MODES)
    p.add_argument("--resume", action="store_true")
    p.add_argument("--batch", action="store_true")
    run(p.parse_args())
