"""Reconstruct the physical choices and replay exact motor messages from recorded receptors."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from .. import verify as optics
from ...debian_choice import live, verify as motor
from . import capture


def private_session(session, root):
    folder = root / f"{session['seed']}-{session['arm']}"
    require(runner.load(folder / "completed.json.gz") == session, "guest completion mismatch")
    rows = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
    require(rows == session["rows"], "raw journal mismatch")
    frames = folder / "frames"
    native = live.display.prior.sensors(frames, rows)
    effects = {tuple(r["pair"]): r for r in native["effects"]}
    for r in rows:
        require(native["tonic"][r["before"]] == r["tonic"] and all(
            effects[r["before"], r["after"]][k] == r[k] for k in ("pixels", "old", "pulse")),
            "native input recalculation failed")
    with TemporaryDirectory() as work:
        raw = {}
        for digest in native["tonic"]:
            path = Path(work) / (digest + ".rgb")
            path.write_bytes(live.ROOM.desktop.read_rgb(frames, digest))
            raw[digest] = {"path": path}
        return optics.measure_pixels(session, raw)


def check_movement(r, p):
    delta = r["after_pose"] - r["before_pose"]
    require(r["step"] == p["step"] and p["changed_pixels"] == r["pixels"], "wrong visual denominator")
    require((p["max_channel_step"] == 0) == (r["pixels"] == 0) == (r["before"] == r["after"]),
            "wrong exact-change measurement")
    require((p["different_pixels_from_first_view"] == 0) == r["repeat_exact"] ==
            (p["max_channel_from_first_view"] == 0), "wrong repeated-pose measurement")
    offsets = p["marker_dx_px"]
    require(len(offsets) == 2, "missing external marker")
    return all(x * -delta > 10 for x in offsets) if delta else all(abs(x) < 1 for x in offsets)


def compare(session, measurements):
    seed, arm = session["seed"], session["arm"]
    native = arm != "uniform"
    require(session["error"] is None, "interrupted lap")
    graph = {"op": "init", "cells": 6543, "contacts": 604430, "ports": 2, "read_us": 43000, "frame_us": 64000}
    require(session["init"] == (graph if native else None), "wrong motor graph")
    require(len(session["rows"]) == live.WARM + live.FREE, "missing steps")
    first = {"0": session["camera_positions"]["0"]}
    start, pose, previous, prior = first["0"], 0, None, None
    choices = Random(seed ^ 0xD17E)
    rows, seen, walked, practised, training = [], {0}, set(), set(), set()
    for n, (r, p) in enumerate(zip(session["rows"], measurements, strict=True), 1):
        key, target = r["key"], r["after_pose"]
        free = n > live.WARM
        if n == live.WARM + 1:
            require(pose == 0 and len(training) == 2, "different warmup")
        require(n == r["step"] and start == r["before"] and pose == r["before_pose"],
                "discontinuous visual history")
        capture.check_receipt(pose, key, target, r["reports"], r["event"])
        repeated = str(target) in first
        require(r["repeat_exact"] == (first.setdefault(str(target), r["after"]) == r["after"]),
                "wrong first image at this pose")
        require(0 < r["display_us"] <= r["elapsed_us"], "inconsistent timing")
        if not free:
            require(key == capture.fixed_key(seed, n) and r["proposal"] is None, "warmup changed")
            training.add((pose, target))
            practised.update((pose, target))
        elif native:
            require(live.chosen(r["proposal"], previous, n) == key, "native key replaced")
        else:
            require(choices.choice(live.KEYS) == key and r["proposal"] is None, "random schedule changed")
        if native:
            payload = live.sensory_request(n, key, r["tonic"], r["pulse"])
            live.audit.verify_receipt(payload, r["receipt"], n, arm == "frozen")
            previous = r["receipt"]
        else:
            require(r["receipt"] is None, "native feedback in external control")
        changed = target != pose
        if free:
            seen.add(target)
            if changed:
                walked.add((pose, target))
        rows.append({"seed": seed, "arm": arm, "step": n, "free": int(free), "key": key,
                     "before_pose": pose, "after_pose": target, "moved": int(changed),
                     "returned": int(changed and prior == target), "blocked": int(not changed and key != "wait"),
                     "changed_pixels": r["pixels"], "max_channel": p["max_channel_step"],
                     "cyan_dx_px": p["marker_dx_px"][0], "amber_dx_px": p["marker_dx_px"][1],
                     "optical_match": int(check_movement(r, p)), "revisited": int(repeated),
                     "repeat_drift": int(not r["repeat_exact"]),
                     "repeat_pixels": p["different_pixels_from_first_view"],
                     "repeat_max_channel": p["max_channel_from_first_view"],
                     "tonic": len(r["tonic"]), "pulses": len(r["pulse"]),
                     "changes": r["receipt"]["changes"] if native else None,
                     "display_us": r["display_us"], "elapsed_us": r["elapsed_us"]})
        prior, pose, start = pose, target, r["after"]
    require(first == session["camera_positions"], "unmatched anchor frames")
    free = rows[live.WARM:]
    stats = {"seed": seed, "arm": arm, "n": len(free), "views": len(seen), "new_views": len(seen - practised),
             "edges": len(walked), "new_edges": len(walked - training),
             **{k: sum(r[k] for r in free) for k in ("moved", "returned", "blocked")},
             **{k: sum(r["key"] == k for r in free) for k in ("left", "right", "wait")},
             "boundary_rgb": sum(r["blocked"] and r["changed_pixels"] > 0 for r in free),
             "moving_pulses": sum(r["moved"] and r["pulses"] > 0 for r in free),
             "boundary_pulses": sum(r["blocked"] and r["pulses"] > 0 for r in free),
             "training_changes": sum(r["changes"] for r in rows[:live.WARM]) if native else None,
             "free_changes": sum(r["changes"] for r in free) if native else None}
    require(stats["moved"] + stats["wait"] + stats["blocked"] == live.FREE, "choice denominator changed")
    return rows, stats


def evaluate(bundle, pixels):
    require(bundle["sources"] == capture.sources() and bundle["binary"] == live.BINARY,
            "changed physical acquisition sources")
    pilot = runner.load(capture.PILOT)
    require(all(s["assets"] == bundle["assets"] for s in pilot["sessions"]), "pilot assets changed")
    sessions = bundle["sessions"]
    require([(r["seed"], r["arm"]) for r in sessions] == list(product(capture.SEEDS, live.ARMS)),
            "unpaired setup")
    steps, by_arm = [], {}
    for session, measurements in zip(sessions, pixels, strict=True):
        rows, stats = compare(session, measurements)
        steps.extend(rows)
        by_arm[stats["seed"], stats["arm"]] = stats
    gates = {}
    for seed in capture.SEEDS:
        active = by_arm[seed, "gated"]
        gates[str(seed)] = all(active["views"] > other["views"] and active["new_edges"] > other["new_edges"]
                               and active["moved"] >= other["moved"]
                               for other in (by_arm[seed, "frozen"], by_arm[seed, "uniform"]))
    summary = {"sessions": len(sessions), "exposure": sum(1 - r["free"] for r in steps),
               "free": sum(r["free"] for r in steps),
               "native_proposals": sum(r["free"] for r in steps if r["arm"] != "uniform"),
               "keys": sum(r["key"] != "wait" for r in steps),
               "moves": sum(r["moved"] for r in steps), "revisits": sum(r["revisited"] for r in steps),
               "optical_matches": sum(r["optical_match"] for r in steps),
               "repeat_drift": sum(r["repeat_drift"] for r in steps),
               "max_repeat_channel": max(r["repeat_max_channel"] for r in steps),
               "online_plasticity": all(by_arm[s, "gated"]["training_changes"] > 0 and
                                        by_arm[s, "gated"]["free_changes"] > 0 for s in capture.SEEDS),
               "behavior_by_start": gates, "behavior": all(gates.values()),
               "technical": all(bool(r["optical_match"]) for r in steps)}
    return {"steps.csv": steps, "sessions.csv": list(by_arm.values())}, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    parser.add_argument("--private", type=Path)
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    require(bool(args.assets) == bool(args.private) and (not args.private or args.binary),
            "private replay needs both lab paths and the pinned binary")
    root = capture.RESULTS
    bundle = runner.load(capture.ARCHIVE)
    pixel_file, report = root / "pixels.json", root / "summary.json"
    if args.private:
        expected = {k: v for k, v in bundle.items() if k != "sessions"}
        require(runner.load(args.private / "sources.json") == expected and
                capture.metadata(args.assets, args.binary) == expected, "different physical or native sources")
        pixels = [private_session(session, args.private) for session in bundle["sessions"]]
        print("verified fresh RGB against receptor evidence and physical journals", flush=True)
    else:
        pixels = runner.load(pixel_file)
    tables, summary = evaluate(bundle, pixels)
    if args.binary:
        binary = args.binary.resolve(strict=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda s: motor.replay_session(s, binary), bundle["sessions"]))
    if args.command == "write":
        require(args.private and args.binary, "first report needs both private and native replay")
        runner.save(pixel_file, pixels)
        runner.save(report, summary)
        for name, rows in tables.items():
            write(root / name, rows)
    else:
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (root / name).read_bytes(), "changed table")
        require(runner.load(pixel_file) == pixels and runner.load(report) == summary, "changed study results")
    print(summary)


if __name__ == "__main__":
    main()
