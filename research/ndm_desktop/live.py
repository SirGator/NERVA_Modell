"""Interactive operator loop. Only the newly launched Debian Live guest is addressed."""

import argparse
import gzip
import json
import os
import select
import sys
import time
from contextlib import ExitStack
from pathlib import Path

from .model import BIN, command, connected, digest
from .vm import ACTIONS, HEIGHT, HERE, ISO, WIDTH, guest


def now():
    return time.monotonic_ns() // 1000


class Journal:
    def __init__(self, path, log):
        self.path = path
        self.log = log
        self.frames = path / "frames"
        self.frames.mkdir()
        self.start = now()

    def write(self, kind, **entry):
        event = dict(kind=kind, us=now() - self.start, **entry)
        print(json.dumps(event, sort_keys=True), file=self.log, flush=True)

    def picture(self, raw):
        key = digest(raw)
        archive = self.frames / f"{key}.rgb.gz"
        if not archive.exists():
            with archive.open("xb") as dst:
                dst.write(gzip.compress(raw, compresslevel=2, mtime=0))
        thumb = self.path / "latest.tmp"
        thumb.write_bytes(f"P6\n{WIDTH} {HEIGHT}\n255\n".encode() + raw)
        thumb.replace(self.path / "latest.ppm")
        return key

    def read(self, vm):
        raw = vm.read()
        at = now() - self.start
        key = self.picture(raw)
        value = vm.receive()
        if value:
            print("Gast", value, flush=True)
            self.write("received", value=value)
        return raw, {"rgb": key, "captured_us": at}


HELP = "run | pause | take | left right up down click a b wait (einzeln) | text ZEILE | quit"


class Operator:
    def __init__(self, batch, log):
        if not batch and not sys.stdin.isatty():
            raise ValueError("use a local terminal for manual input, or --batch")
        self.interactive = not batch
        self.state = "pause" if self.interactive else "run"
        self.log = log
        if self.interactive:
            print(HELP, flush=True)

    def poll(self, vm, timeout=0):
        if not self.interactive or not select.select([sys.stdin], [], [], timeout)[0]:
            return
        line = sys.stdin.readline()
        cmd = line.rstrip("\n") if line else "quit"
        if cmd in ("run", "pause", "take", "quit"):
            self.state = cmd
            self.log.write("control", state=cmd)
            print(cmd, flush=True)
        elif self.state == "take" and cmd in ACTIONS:
            vm.act(cmd, "manual")
            self.log.write("manual", action=cmd, xy=vm.xy)
            time.sleep(0.1)
            _, row = self.log.read(vm)
            self.log.write("manual_after", **row)
        elif cmd.startswith("text ") and self.state in ("pause", "take"):
            try:
                vm.send_text(cmd[5:])
            except ValueError as exc:
                print(exc, flush=True)
                return
            self.log.write("text", length=len(cmd[5:]))
            time.sleep(0.15)
            _, row = self.log.read(vm)
            self.log.write("text_after", **row)
        else:
            print(HELP, flush=True)


def session(args, log, vm):
    path = log.path
    print("Debian bereit", flush=True)
    for i in range(args.passive):
        _, row = log.read(vm)
        log.write("passive", index=i + 1, **row)
        time.sleep(0.1)

    operator = Operator(args.batch, log)
    if operator.interactive:
        _, row = log.read(vm)
        log.write("preview", **row)
    with ExitStack() as stack:
        model = stack.enter_context(connected(path, command(args.seed, args.sensor)))
        done = 0
        while done < args.steps:
            operator.poll(vm, 0 if operator.state == "run" else 0.1)
            if operator.state == "quit":
                break
            if operator.state != "run":
                continue
            raw, row = log.read(vm)
            tick = model.step(raw)
            done += 1
            if tick.get("step") != done:
                raise RuntimeError("model clock diverged")
            # Pause or takeover requested during inference cancels the physical output.
            operator.poll(vm)
            action = tick["action"] if operator.state == "run" else None
            if action is not None:
                vm.act(action, "model")
            log.write("live", **row, result=tick, applied=action, xy=vm.xy)
            if operator.interactive or done % 25 == 0:
                print(done, action, tick["pixels"], tick["spikes"], flush=True)
            if done == args.restart:
                checkpoint = path / "restart.ndm"
                key = model.save(checkpoint)
                stack.close()
                log.write("restart", step=done, sha256=key)
                model = stack.enter_context(connected(path, ["--resume", str(checkpoint)]))
            time.sleep(0.1)
        if done:
            _, row = log.read(vm)
            log.write("tail", **row)
            log.write("final", step=done, sha256=model.save(path / "end.ndm"))
    return done


def main(args):
    os.umask(0o077)
    if not (
        1 <= args.steps <= 100000 and 0 <= args.restart < args.steps and 0 <= args.passive <= 10000
    ):
        raise ValueError("invalid limits")
    if not args.batch and not sys.stdin.isatty():
        raise ValueError("manual mode needs a terminal")
    binary = digest(BIN.read_bytes())
    folder = args.folder.resolve()
    folder.mkdir(parents=True)
    with (folder / "journal.jsonl").open("x") as stream:
        log = Journal(folder, stream)
        sources = [*HERE.glob("*.py"), HERE / "boot.sh", HERE / "PLAN.md"]
        log.write(
            "start",
            binary=binary,
            iso=ISO,
            dimensions=[WIDTH, HEIGHT],
            seed=args.seed,
            sensor=args.sensor,
            restart=args.restart,
            batch=args.batch,
            steps=args.steps,
            passive=args.passive,
            step_us=100000,
            sources={p.name: digest(p.read_bytes()) for p in sources},
        )
        try:
            with guest(folder) as vm:
                done = session(args, log, vm)
            if binary != digest(BIN.read_bytes()):
                raise RuntimeError("binary changed")
            log.write("stop", steps=done)
        except BaseException as exc:
            log.write("abort", reason=type(exc).__name__)
            raise


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--steps", type=int, default=200)
    p.add_argument("--seed", type=int, default=85010)
    p.add_argument("--sensor", type=int, default=8510)
    p.add_argument("--restart", type=int, default=0, help="restart after this step, 0 disables")
    p.add_argument("--passive", type=int, default=0)
    p.add_argument("--batch", action="store_true", help="finite autonomous trial, no human input")
    main(p.parse_args())
