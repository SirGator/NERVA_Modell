"""Replay a relocated workbench frame with three receptor histories."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess

from baby0.state import atomic, fingerprint, load
from baby0.vm import require
from ndm_desktop.model import digest


def summary(rows):
    quorums = [sum(v is not None for v in row["quorum_us"]) for row in rows]
    return dict(first_quorums=quorums[0], first_action=rows[0]["action"],
                quorum_counts=dict(sorted(Counter(quorums).items())),
                actions=dict(sorted(Counter(r["action"] for r in rows).items())),
                last_quorums=quorums[-16:],
                last_actions=[r["action"] for r in rows[-16:]])


def audit_permutation(base, adapted, remapped, transient):
    def trains(pulses):
        addresses = {}
        for timestamp, address in pulses:
            addresses.setdefault(address, []).append(timestamp)
        return addresses

    changed = 0
    for i, (reference, treatment, control) in enumerate(zip(base, adapted, remapped, strict=True)):
        base_pulses, active, permuted = (row["input_pulses"] for row in (reference, treatment, control))
        require(sorted((t, a % 6) for t, a in active) == sorted((t, a % 6) for t, a in permuted),
                "control changed pulse timing, colour or polarity")
        base_trains, active_trains, control_trains = (trains(p) for p in (base_pulses, active, permuted))
        for address in base_trains.keys() | active_trains.keys() | control_trains.keys():
            unchanged = base_trains.get(address) == active_trains.get(address)
            require(not unchanged or active_trains.get(address) == control_trains.get(address),
                    "control changed an untouched train")
        if i >= transient:
            require(base_pulses == active == permuted, "the shared input suffix differs")
        changed += active != permuted
    require(changed > 0, "the permutation did not change any observation")
    return changed


def compare(checkpoint, context, output, binary, windows, transient_windows=None, shifts=(), freeze=False):
    os.umask(0o077)
    require(windows > 0, "use a positive window count")
    require(not shifts or (transient_windows and 0 < transient_windows < windows
                           and len(set(shifts)) == len(shifts) and min(shifts) > 0),
            "use distinct positive shifts and an intervention with a common tail")
    report = load(context / "report.json")
    require(fingerprint(checkpoint) == report["model"], "probe checkpoint differs")
    captures = report["results"]
    require(len(captures) == 4, "expected two layouts and two cursor positions")
    current, previous = captures[0]["layout"], captures[-1]["layout"]
    positions = [tuple(row["xy"]) for row in captures if row["layout"] == current]
    require(current != previous and len(set(positions)) == 2, "invalid paired captures")
    indexed = {(row["layout"], tuple(row["xy"])): row for row in captures}

    def frame(index, label, xy):
        baseline = indexed[index, xy]
        path = context / f"layout-{index}" / label / "probe.rgb"
        require(digest(path.read_bytes()) == baseline["digest"], "changed captured frame")
        return path.resolve(), baseline

    output.mkdir(mode=0o700, parents=True)
    results = []
    for label, xy in zip(("current", "previous"), positions, strict=True):
        target, recorded = frame(current, label, xy)
        primer, _ = frame(previous, label, xy)
        common = dict(checkpoint=str(checkpoint.resolve()), frame=str(target),
                      width=1280, height=800, windows=windows)
        if transient_windows is not None:
            common["transient_windows"] = transient_windows
        if shifts:
            common["audit_pulses"] = True
        if freeze:
            common["freeze"] = True
        trials = {}
        arms = [("contrast", None), ("same-frame", target), ("previous-layout", primer)]
        arms.extend((f"shift-{shift}", primer) for shift in shifts)
        for arm, prior in arms:
            plan = dict(common, prior=str(prior) if prior is not None else None)
            if arm.startswith("shift-"):
                plan["address_shift"] = int(arm.split("-")[-1])
            run = subprocess.run([binary.resolve(), "--probe-receptors"], input=json.dumps(plan),
                                 text=True, capture_output=True, check=True)
            rows = [json.loads(line) for line in run.stdout.splitlines()]
            require([row["step"] for row in rows] == list(range(report["checkpoint"] + 1,
                                                             report["checkpoint"] + windows + 1)),
                    "receptor probe changed the native clock")
            require(all(row["topology"] == recorded["topology"] for row in rows), "graph differs")
            if freeze:
                require(all(row["changes"] == 0 for row in rows), "plastic weights changed in frozen probe")
            trials[arm] = rows
            (output / f"{label}-{arm}.jsonl").write_text(run.stdout)
        if not freeze:
            require(all(trials["contrast"][0][key] == value for key, value in recorded.items()
                        if key not in {"layout", "xy", "digest"}),
                    "first control response differs from the guest probe")
        require(trials["contrast"] == trials["same-frame"], "stationary receptor control differs")
        audit = {f"shift-{shift}": audit_permutation(trials["contrast"], trials["previous-layout"],
                                                   trials[f"shift-{shift}"], transient_windows)
                 for shift in shifts}
        metrics = {arm: summary(rows) for arm, rows in trials.items()}
        if transient_windows and transient_windows < windows:
            for arm, rows in trials.items():
                metrics[arm]["shared_tail"] = summary(rows[transient_windows:])
        results.append(dict(xy=xy, target=recorded["digest"], prior=indexed[previous, xy]["digest"],
                            permuted_windows=audit, arms=metrics))
    atomic(output / "report.json", dict(model=report["model"], binary=fingerprint(binary),
                                        windows=windows, checkpoint=report["checkpoint"],
                                        transient_windows=transient_windows, freeze=freeze,
                                        shifts=shifts, results=results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("context", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--windows", type=int, default=128)
    parser.add_argument("--transient-windows", type=int)
    parser.add_argument("--shifts", type=int, nargs="+", default=())
    parser.add_argument("--freeze", action="store_true")
    compare(**vars(parser.parse_args()))
