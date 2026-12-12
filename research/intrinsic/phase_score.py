"""H131. Summarize actual submissions and matched prompt pairs after both replays.

The physical image after every Enter still needs inspection. A text candidate
alone is insufficient to certify command execution in the VM.
"""
import argparse
from collections import Counter
import os
from pathlib import Path

from observatory import journal
from .audit import require
from .binding_score import describe, initial
from .phase_audit import TEST, TRAIN
from .terminal_audit import read


def trials(rows):
    result = describe(rows)
    result["target_present"] = [t["trial"] for t in rows if Counter(t["target"]) <= Counter(t["taps"])]
    result["candidate"] = [line["i"] for line in result["submissions"] if line["candidate"]]
    result["first_ports"] = [[initial(t), t["target"][0]] for t in rows]
    return result


def compare(group):
    out = trials(group["trials"])
    pairs = []
    for i, measures in enumerate(group["pairs"]):
        left, right = group["trials"][2*i:2*i+2]
        require([left["task"], right["task"]] == measures["tasks"] == [[8, 9], [12, 13]][i], "question pair")
        first = next((j for j, (a, b) in enumerate(zip(left["slots"], right["slots"], strict=True))
                      if a != b), None)
        width = 17 if first is None else first+2
        inside, outside = measures["sensor_inside_word"], measures["sensor_outside_word"]
        require(first == measures["first_choice"] and len(inside) == len(outside) == width, "pair length")
        pairs.append(dict(first=first, only_word=min(inside) > 0 and max(outside) == 0,
                          first_ports=[initial(left), initial(right)], in_pixels=sorted(set(inside)),
                          out_pixels=sorted(set(outside)), trials=trials([left, right])))
    require(len(pairs) == 2, "missing pair")
    return dict(**out, Show=pairs[0], Report=pairs[1])


def checked(root, role, motor_path):
    folder = root/role
    full = read(folder/"audit.json")
    quick = read(folder/"audit-quick.json")
    independent = read(motor_path/(role+".json"))
    manifest = journal.fingerprint(folder/"meta.json")
    require(full == dict(quick, peak=full["peak"], replayed=True) and quick["replayed"] is False and
            full["protocol"] == independent["protocol"] == "H131" and full["role"] == independent["role"] == role and
            full["windows"] == independent["windows"] and
            full["manifest_sha256"] == manifest == independent["manifest"] and
            independent["journal"] == journal.fingerprint(folder/"journal.jsonl") and
            independent["build"] == journal.fingerprint(motor_path/"build.json") and
            independent["source"] == journal.fingerprint(Path(__file__).with_name("phase_check.py")), "audit mismatch")
    meta = read(folder/"meta.json")
    for run, receipt in zip(meta["runs"], independent["runs"], strict=True):
        require(run["after"] == full["endpoints"][run["save"]]["sha256"] == receipt["after"] and
                receipt["before"] == run["before"], "checkpoint mismatch")
    return full


def analyze(root, motor_path):
    practice = checked(root, "train", motor_path)
    tests = checked(root, "tests", motor_path)
    require(set(practice["arms"]) == set(TRAIN) and set(tests["arms"]) == set(TEST), "missing arm")
    exercise = {a: trials(v["trials"]) for a, v in practice["arms"].items()}
    test = {a: compare(v) for a, v in tests["arms"].items()}
    main = {a: test[a+"8"]["Report"]["trials"] for a in ("phase_quarter", "quarter")}
    return dict(protocol="H131", archive={role: journal.fingerprint(root/role/"audit.json") for role in ("train", "tests")},
                train=exercise, tests=test, primary_comparison=main)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("motors", type=Path)
    args = cli.parse_args()
    result = analyze(args.archive.resolve(), args.motors.resolve())
    for arm, t in result["primary_comparison"].items():
        print(arm, "literal", t["strict"], "candidates", t["candidate"], "first", t["first"])
    journal.store(args.archive/"score.json", result)
