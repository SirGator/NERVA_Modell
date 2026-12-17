"""Balanced physical Euler circuits using only the published Blender keyboard path."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from multiprocessing import get_context
from pathlib import Path
import traceback
from unittest.mock import patch

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .. import capture as plane, verify as optics

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
KEYS = ("left", "right", "down", "up")
ORDERS = ("forward", "reverse")
POSES = tuple(product(range(-2, 3), repeat=2))
CENTER = (0, 0)


def target(pose, key):
    return tuple(plane.endpoint(pose, key))


def route(order):
    require(order in ORDERS, "unknown circuit")
    priority = KEYS if order == "forward" else tuple(reversed(KEYS))
    todo = {p: list(reversed(priority)) for p in POSES}
    stack, reverse = [(CENTER, None)], []
    while stack:
        pose, incoming = stack[-1]
        if todo[pose]:
            key = todo[pose].pop()
            stack.append((target(pose, key), key))
        else:
            stack.pop()
            if incoming is not None:
                reverse.append(incoming)
    observed, seen, actions = set(), set(), []
    pose = CENTER
    for key in reversed(reverse):
        if pose not in seen:
            actions.append("wait")
            seen.add(pose)
        observed.add((pose, key))
        actions.append(key)
        pose = target(pose, key)
    require(pose == CENTER and len(actions) == 125 and observed == set(product(POSES, KEYS)),
            "incomplete Euler circuit")
    return actions


def metadata(assets):
    info = plane.metadata(assets)
    pilot = runner.load(optics.ARCHIVE)
    require(all(pilot[k] == v for k, v in info.items()), "changed Blender laboratory")
    return {"guest": info, "orders": {order: route(order) for order in ORDERS},
            "plan": fingerprint(HERE / "PLAN.md"), "capture": fingerprint(Path(__file__)),
            "reference": fingerprint(optics.ARCHIVE)}


def collect(root, assets, order):
    folder = root / order
    folder.mkdir(mode=0o700)
    session = {"order": order, "error": None}
    actions = route(order)
    try:
        # Only the experimental sequence changes. The device, guest, modal receipt
        # and RGB acquisition are exactly the original physical implementation.
        with plane.guest(assets, folder) as vm, patch.object(plane, "schedule", lambda: actions):
            session.update(plane.lap(vm, folder))
    except Exception as error:
        (folder / "error.log").write_text(traceback.format_exc())
        journal = folder / "journal.jsonl"
        partial = [json.loads(row) for row in journal.read_text().splitlines()] if journal.exists() else []
        session.update(error=type(error).__name__, rows=partial)
    runner.save(folder / "completed.json.gz", session)
    print(order, session["error"] or "complete", len(session["rows"]), flush=True)
    return session


def capture(root, assets):
    require(not root.is_relative_to(plane.viewport.LAB.parent) and not root.exists(),
            "private screen directory must be fresh")
    info = metadata(assets)
    root.mkdir(mode=0o700, parents=True)
    runner.save(root / "sources.json", info)
    with ProcessPoolExecutor(max_workers=2, mp_context=get_context("spawn")) as workers:
        sessions = [workers.submit(collect, root, assets, order) for order in ORDERS]
        sessions = [job.result() for job in sessions]
    require(metadata(assets) == info, "inputs changed")
    runner.save(root / "capture.json.gz", info | {"sessions": sessions})
    require(not any(s["error"] for s in sessions), "incomplete journals retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    capture(args.private.resolve(), args.assets.resolve(strict=True))
