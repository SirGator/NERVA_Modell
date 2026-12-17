"""Replay the published native motion graph on the isolated Blender captures."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from subprocess import run

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

NATIVE = "8d218ba91ea6cdf39b8ecaf040ad858f34515f61"
ARCHIVE = Path(__file__).parent / "results" / "observations.json.gz"
OBSERVATIONS = "40672093705c8710e67bdd951e72a2e47b4691f51fec832cb5b2bde721fd9649"
MODES = ("intact", "cut_to_pools", "cut_after", "reversed")
PANELS = ("cyan", "amber")
UPSTREAM = ("before", "after", "paired", "evidence")
DOWNSTREAM = ("fast", "slow", "fast_flags", "slow_flags", "mixed")


def measure(binary, cases, data, relay=None):
    def replay(mode):
        order = ("after", "before") if mode == "reversed" else ("before", "after")
        pairs = [{"before": data["stimuli"][row[order[0]]], "after": data["stimuli"][row[order[1]]]}
                 for _, row in cases]
        payload = {"mode": "intact" if mode == "reversed" else mode, "pairs": pairs}
        if relay is not None:
            payload["relay"] = relay
        child = run([binary], input=json.dumps(payload), text=True, capture_output=True, timeout=360)
        require(child.returncode == 0, f"{mode} failed: {child.stderr}")
        result = json.loads(child.stdout)
        require(len(result["trials"]) == len(cases), "incomplete native replay")
        return mode, result

    with ThreadPoolExecutor(max_workers=2) as workers:
        return dict(workers.map(replay, MODES))


def distance(x, y, point):
    return max(abs(x - point["x"]), abs(y - point["y"]))


def motion_evidence(trial, before, after, direction):
    counts = {name: [0, 0] for name in PANELS}
    for cell in trial["evidence"]:
        dx = cell["dx"]
        if dx * direction <= 0:
            continue
        x, y = 40 * (cell["x"] + 0.5), 40 * (cell["y"] + 0.5)
        for name in PANELS:
            if max(distance(x, y, before[name]), distance(x + 40 * dx, y, after[name])) <= 100:
                counts[name][abs(dx) - 1] += 1
    return counts


def native_fields(trial, before, after, direction):
    counts = {name: [0, 0] for name in PANELS}
    centers = {name: {axis: (before[name][axis] + after[name][axis]) / 2 for axis in ("x", "y")}
               for name in PANELS}
    for index, field in enumerate(("slow", "fast")):
        for cell in trial[field]:
            if cell["direction"] != direction:
                continue
            x, y = 40 * (cell["x"] + 0.5), 40 * (cell["y"] + 0.5)
            sites = [name for name, point in centers.items() if distance(x, y, point) <= 100]
            if len(sites) == 1:
                counts[sites[0]][index] += 1
    return counts


def order(counts, fast):
    if not all(sum(pair) for pair in counts.values()):
        return "silent"
    slow = next(name for name in PANELS if name != fast)
    a = counts[fast][1] * sum(counts[slow])
    b = counts[slow][1] * sum(counts[fast])
    return "correct" if a > b else "tie" if a == b else "wrong"


def spatial(spikes):
    return {(r["x"], r["y"], r["channel"], r["dx"]) for r in spikes}


def audit(cases, data, native):
    budgets = {tuple(result[key] for key in ("cells", "contacts", "regions"))
               for result in native.values()}
    require(len(budgets) == 1, "changed budgets under intervention")
    (cells, contacts, regions), = budgets
    results = defaultdict(Counter)
    rotation, pairs, trials = defaultdict(list), defaultdict(set), []
    for i, (session, row) in enumerate(cases):
        runs = {mode: result["trials"][i] for mode, result in native.items()}
        intact = runs["intact"]
        cut = runs["cut_to_pools"]
        require(all(cut[key] == intact[key] for key in UPSTREAM) and
                all(not cut[key] for key in DOWNSTREAM), "field cut changed upstream or retained fields")
        cut_after = runs["cut_after"]
        require(cut_after["before"] == intact["before"] and
                not any(cut_after[key] for key in (*UPSTREAM[2:], *DOWNSTREAM)),
                "after cut retained a correspondence")
        reverse = {(x + dx, y, channel, -dx) for x, y, channel, dx in spatial(intact["evidence"])}
        require(reverse == spatial(runs["reversed"]["evidence"]), "reversal lost a local correspondence")
        scene, condition = session["scene"], session["condition"]
        group = f"{scene}/{condition}"
        counter = results[group]
        pair = (row["before"], row["after"])
        if condition == "rotation":
            rotation[row["step"]].append(intact)
        if row["before_pose"] == row["after_pose"]:
            counter["static"] += 1
            counter["static_silent"] += not any(intact[k] for k in ("evidence", *DOWNSTREAM))
            continue
        pairs[group].add(pair)
        direction = 1 if row["key"] == "left" else -1
        before, after = (data["panels"][key] for key in pair)
        shifts = {name: after[name]["x"] - before[name]["x"] for name in PANELS}
        faster = max(PANELS, key=lambda name: abs(shifts[name]))
        counts = {"evidence": motion_evidence(intact, before, after, direction),
                  "fields": native_fields(intact, before, after, direction)}
        status = {level: order(values, faster) for level, values in counts.items()}
        counter["changes"] += 1
        counter["signed_evidence"] += int({dx > 0 for _, _, _, dx in spatial(intact["evidence"])} ==
                                          {direction > 0})
        for level, outcome in status.items():
            counter[f"{level}_{outcome}"] += 1
        if status["fields"] == "correct":
            counter[f"fields_correct_{row['key']}"] += 1
        trials.append({"scene": scene, "condition": condition, "step": row["step"], "key": row["key"],
                       "shift_px": shifts, "faster": faster, "counts": counts, "status": status})
    require(all(len(twins) == 2 for twins in rotation.values()), "unbalanced rotational comparisons")
    passed = all(row["fields_correct"] >= 6 and row["fields_correct_left"] and row["fields_correct_right"]
                 for key, row in results.items() if key.endswith("/translation"))
    return {"total_steps": len(cases), "inventory": {"cells": cells, "contacts": contacts, "regions": regions},
            "same_rotation_output": sum(a == b for a, b in rotation.values()),
            "rotation_pairs": len(rotation), "static_pass": all(r["static_silent"] == r["static"]
                                                               for r in results.values()),
            "translation_gate": passed,
            "groups": {key: dict(values) | {"different_motion_pairs": len(pairs[key])}
                       for key, values in results.items()}, "motions": trials}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--archive", default=ARCHIVE, type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify-against", type=Path)
    options = parser.parse_args()
    require(fingerprint(options.archive) == OBSERVATIONS, "different Blender observations")
    binary = options.binary.resolve()
    signature = fingerprint(binary)
    data = runner.load(options.archive)
    cases = [(session, row) for session in data["sessions"] for row in session["rows"]]
    native = measure(binary, cases, data)
    require(fingerprint(binary) == signature, "native executable changed during replay")
    history = [(session["scene"], session["condition"], row["step"]) for session, row in cases]
    output = {"run": {"model": NATIVE, "binary": signature, "archive": OBSERVATIONS,
                       "native": runner.digest({"cases": history, "outputs": native})},
              **audit(cases, data, native)}
    if options.verify_against:
        require(runner.encode(output) == runner.encode(runner.load(options.verify_against)),
                "different native outputs or physical analysis")
    require(not options.output.exists(), "preserve previous measurement")
    runner.save(options.output, output)
    print(output["groups"], flush=True)


if __name__ == "__main__":
    main()
