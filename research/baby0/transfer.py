"""Paired offline probes from a common guest snapshot and independent model states."""

import argparse
import time
from pathlib import Path

from ndm_desktop.model import digest
from ndm_desktop.vm import DIRECTIONS

from .state import atomic, detach, environment, load, locked, organism, verify
from .vm import FUNCTIONS, guest, require

ARMS = ("joint", "initial", "frozen", "random")


def probe(args):
    source = args.source.resolve(strict=True)
    shared, guest_state = verify(source / "joint")
    joint = load(source / "joint" / "manifest.json")
    require(joint["arm"] == "joint", "shared guest must come from the joint arm")
    require(environment() == joint["environment"], "different offline guest or native model binary")
    if args.arm == "initial":
        config, model_path, model_digest, start_step = joint, None, None, 0
    else:
        directory, model_state = verify(source / args.arm)
        config = load(source / args.arm / "manifest.json")
        require(config["arm"] == args.arm and all(
            config[key] == joint[key] for key in ("seed", "sensor", "environment")
        ), "incompatible paired model")
        require(model_state["step"] == guest_state["step"], "unmatched model age")
        model_path = directory / "model.ndm"
        model_digest = model_state["files"]["model.ndm"]
        start_step = model_state["step"]

    output = args.output.absolute()
    with locked(output, False):
        with (guest(output, shared / "vm.bin", tuple(guest_state["xy"])) as vm,
              organism(output, config, model_path) as model):
            deadline = time.monotonic() + 3
            while digest(vm.read()) != guest_state["after"]:
                require(time.monotonic() < deadline, "guest image differs after restore")
                time.sleep(0.05)
            for _ in range(args.moves):
                vm.act(args.direction, "probe")
            screen, _ = vm.settled_frame()
            initial_frame = digest(screen)
            deadline = time.monotonic() + 3
            while args.start_frame is not None and initial_frame != args.start_frame:
                require(time.monotonic() < deadline, "probe start image differs")
                screen, _ = vm.settled_frame()
                initial_frame = digest(screen)
            start_xy = vm.xy
            require(tuple(start_xy) != tuple(guest_state["xy"]), "cursor did not move")
            detach(model)
            rows = []
            for offset in range(1, args.steps + 1):
                started = time.monotonic()
                tick = model.step(screen)
                require(tick["step"] == start_step + offset and tick["mode"] == config["arm"],
                        "model clock or arm")
                impact = vm.act(tick["action"], "model")
                time.sleep(max(0.0125, 0.061 - (time.monotonic() - started)))
                after, _ = vm.settled_frame()
                rows.append(dict(step=offset, rgb=digest(screen), after=digest(after),
                                 action=tick["action"], event=impact["event"], xy=impact["xy"],
                                 changes=tick["changes"], growth=tick["growth"]))
                screen = after

        hits = [row["step"] for row in rows
                if row["event"].get("click") == args.target and row["event"].get("used")]
        atomic(output / "probe.json", dict(
            arm=args.arm, seed=config["seed"], sensor=config["sensor"],
            guest_step=guest_state["step"], guest_digest=guest_state["files"]["vm.bin"],
            model_step=start_step, model_digest=model_digest,
            direction=args.direction, moves=args.moves, start_xy=start_xy,
            start_frame=initial_frame, target=args.target, first_hit=hits[0] if hits else None,
            hits=len(hits), steps=rows,
        ), durable=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="directory with joint, frozen and random runs")
    parser.add_argument("output", type=Path)
    parser.add_argument("--arm", choices=ARMS, required=True)
    parser.add_argument("--target", choices=FUNCTIONS, required=True)
    parser.add_argument("--direction", choices=tuple(DIRECTIONS), required=True)
    parser.add_argument("--moves", type=int, default=8, choices=range(1, 21), metavar="1..20")
    parser.add_argument("--steps", type=int, default=60, choices=range(1, 601), metavar="1..600")
    parser.add_argument("--start-frame", help="required SHA-256 of the frame after displacement")
    probe(parser.parse_args())
