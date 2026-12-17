"""Audit the recorded hardware path, optionally retransducing RGB and replaying Rust."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import live
from ..debian import verify as optics


def compare(session, original):
    require(session["error"] is None, "interrupted guest")
    seed, arm = session["seed"], session["arm"]
    native = arm != "uniform"
    expected = {"op": "init", "cells": 6543, "contacts": 604430, "ports": 2,
                "read_us": 43000, "frame_us": 64000}
    require(session["init"] == (expected if native else None), "wrong native graph")
    require(len(session["rows"]) == live.WARM + live.FREE, "truncated guest lap")
    ordered = [r["rgb"] for r in original["inputs"]]
    state, previous, prior = ordered[2], None, None
    effects = {tuple(r["pair"]): r for r in original["effects"]}
    choices = Random(seed ^ 0xD17E)
    training, seen, walked, practised, rows = set(), {state}, set(), set(), []
    for n, row in enumerate(session["rows"], 1):
        free = n > live.WARM
        if n == live.WARM + 1:
            require(state == ordered[2] and len(training) == 2, "wrong initial exposure")
        before, key, after = row["before"], row["key"], row["after"]
        require(row["step"] == n and state == before and row["tonic"] == original["tonic"][state],
                "lost continuous visual input")
        require(0 < row["display_us"] <= row["elapsed_us"], "inconsistent elapsed time")
        live.check_surface(before, key, row["reports"], row["event"], after, ordered)
        if before == after:
            require(not row["pixels"] and not row["pulse"] and not row["old"], "false change")
        else:
            require(all(row[k] == effects[before, after][k] for k in ("pixels", "old", "pulse")),
                    "prior display assay differs")
        proposal, receipt = row["proposal"], row["receipt"]
        forecast = exact = positive = None
        if not free:
            require(key == live.fixed_key(seed, n) and proposal is None, "changed warmup")
            training.add((before, after))
            practised.update((before, after))
        elif native:
            require(key == live.chosen(proposal, previous, n), "native motor output was overridden")
            if key != "wait":
                output = proposal["forecast"][live.as_motor(key)]
                cutoff = min(t for t in proposal["quorum_us"] if t is not None)
                predicted = {a for t, a in output if t < cutoff}
                measured = {a for _, a in row["pulse"]}
                forecast = len(predicted)
                positive = int(bool(predicted))
                exact = int(bool(measured) and predicted == measured)
        else:
            require(key == choices.choice(live.KEYS) and proposal is None, "random schedule changed")
        if native:
            payload = live.sensory_request(n, key, row["tonic"], row["pulse"])
            live.audit.verify_receipt(payload, receipt, n, arm == "frozen")
            previous = receipt
        else:
            require(receipt is None, "random arm used native output")
        if free:
            seen.add(after)
            if before != after:
                walked.add((before, after))
        rows.append({"seed": seed, "arm": arm, "step": n, "free": int(free), "key": key,
                     "hardware": None if key == "wait" else row["event"]["hardware"],
                     "start": ordered.index(before) - 2, "end": ordered.index(after) - 2,
                     "changed": int(before != after), "pixels": row["pixels"],
                     "tonic": len(row["tonic"]), "pulses": len(row["pulse"]),
                     "returned": int(free and prior == after and before != after),
                     "novel": int(free and before != after and (before, after) not in training),
                     "forecast": forecast, "positive": positive, "exact_nonempty": exact,
                     "changes": receipt["changes"] if native else None,
                     "display_us": row["display_us"], "elapsed_us": row["elapsed_us"]})
        prior, state = before, after
    free = rows[live.WARM:]
    changes = sum(r["changes"] for r in free) if native else None
    stats = {"seed": seed, "arm": arm, "n": len(free), "views": len(seen),
             "new_views": len(seen - practised), "edges": len(walked), "new_edges": len(walked - training),
             "visible": sum(r["changed"] for r in free), "returned": sum(r["returned"] for r in free),
             "left": sum(r["key"] == "left" for r in free), "right": sum(r["key"] == "right" for r in free),
             "wait": sum(r["key"] == "wait" for r in free),
             "blocked": sum(r["key"] != "wait" and not r["changed"] for r in free),
             "positive": sum(r["positive"] or 0 for r in free) if native else None,
             "exact_nonempty": sum(r["exact_nonempty"] or 0 for r in free) if native else None,
             "training_changes": sum(r["changes"] for r in rows[:live.WARM]) if native else None,
             "free_changes": changes}
    require(stats["visible"] + stats["blocked"] + stats["wait"] == live.FREE,
            "changed physical denominator")
    return rows, stats


def evaluate(bundle):
    require(bundle["display"] == live.DISPLAY and bundle["sources"] == live.sources()
            and bundle["binary"] == live.BINARY, "changed source or hardware signatures")
    original = runner.load(live.display.ARCHIVE)
    optics.compare(original)
    sessions = bundle["sessions"]
    require([(r["seed"], r["arm"]) for r in sessions] == list(product(live.SEEDS, live.ARMS)),
            "incomplete matched cohort")
    steps, by_arm = [], {}
    for session in sessions:
        rows, stats = compare(session, original)
        steps.extend(rows)
        by_arm[stats["seed"], stats["arm"]] = stats
    gates = {}
    for seed in live.SEEDS:
        active = by_arm[seed, "gated"]
        gates[str(seed)] = all(active["views"] > other["views"] and
                               active["new_edges"] > other["new_edges"] and
                               active["visible"] >= other["visible"]
                               for other in (by_arm[seed, "frozen"], by_arm[seed, "uniform"]))
    summary = {"sessions": len(sessions), "exposure": sum(1 - r["free"] for r in steps),
               "free": sum(r["free"] for r in steps),
               "native_proposals": sum(r["free"] for r in steps if r["arm"] != "uniform"),
               "keys": sum(r["key"] != "wait" for r in steps),
               "wait": sum(r["key"] == "wait" for r in steps),
               "online_plasticity": all(by_arm[s, "gated"]["training_changes"] > 0 and
                                        by_arm[s, "gated"]["free_changes"] > 0 for s in live.SEEDS),
               "behavior_by_start": gates, "behavior": all(gates.values())}
    return {"steps.csv": steps, "sessions.csv": list(by_arm.values())}, summary


def private_session(session, rendered, root):
    from PIL import Image

    folder = root / f"{session['seed']}-{session['arm']}"
    require(runner.load(folder / "completed.json.gz") == session, "guest material changed")
    journal = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
    require(journal == session["rows"], "raw guest journal changed")
    frames = folder / "frames"
    seen = {r[k] for r in journal for k in ("before", "after")}
    for item in live.display.render_inputs(rendered):
        if item["rgb"] in seen:
            with Image.open(rendered / item["name"]) as source:
                require(source.tobytes() == live.ROOM.desktop.read_rgb(frames, item["rgb"]),
                        "private guest RGB differs from rendered PNG")
    native = live.display.prior.sensors(frames, journal)
    effects = {tuple(r["pair"]): r for r in native["effects"]}
    for r in journal:
        require(native["tonic"][r["before"]] == r["tonic"] and
                all(effects[r["before"], r["after"]][k] == r[k] for k in ("pixels", "old", "pulse")),
                "repeat transduction mismatch")


def replay_session(session, binary):
    seed, arm = session["seed"], session["arm"]
    if arm == "uniform":
        return
    with live.engine.host(binary) as request:
        require(request(live.initial(seed, arm)) == session["init"], "startup mismatch")
        for r in session["rows"]:
            if r["step"] > live.WARM:
                require(request({"op": "propose", "tonic": r["tonic"]}) == r["proposal"],
                        "nonreproducible proposal")
            payload = live.sensory_request(r["step"], r["key"], r["tonic"], r["pulse"])
            require(request(payload) == r["receipt"], "nonreproducible receipt")
    print("verified", seed, arm, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    parser.add_argument("--private", type=Path)
    parser.add_argument("--rendered", type=Path)
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    require(bool(args.private) == bool(args.rendered), "supply both private paths or neither")
    bundle = runner.load(live.ARCHIVE)
    tables, summary = evaluate(bundle)
    if args.private:
        original = runner.load(live.display.ARCHIVE)
        require(live.display.render_inputs(args.rendered) == original["inputs"] and
                all(original[k] == v for k, v in live.display.metadata().items()), "display setup changed")
        require(runner.load(args.private / "sources.json") == {k: v for k, v in bundle.items()
                                                               if k != "sessions"}, "private inputs differ")
        for session in bundle["sessions"]:
            private_session(session, args.rendered, args.private)
        print("verified physical journal and receptor replay", flush=True)
    if args.binary:
        binary = args.binary.resolve(strict=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda s: replay_session(s, binary), bundle["sessions"]))
    result = live.RESULTS / "summary.json"
    if args.command == "write":
        require(args.private and args.binary, "first report needs private RGB and native verification")
        runner.save(result, summary)
        for name, rows in tables.items():
            write(live.RESULTS / name, rows)
    else:
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (live.RESULTS / name).read_bytes(), "changed table")
        require(runner.load(result) == summary, "changed summary")
    print(summary)


if __name__ == "__main__":
    main()
