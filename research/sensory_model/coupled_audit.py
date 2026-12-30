"""Audit motor conduction, physical feedback and paired choices from native spikes."""

import json
import lzma
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.trials import digest, read

from .coupled_inputs import KINDS, build

BASE = Path(__file__).with_name("results")
ARMS = (*range(16), 31)


def physical(row, outputs, disconnected, counts):
    # Even without attenuation 3 × 0.332 < 1. The maximum source/actuator
    # distance is sqrt(0.9² + 0.7² + 0.8²), so four synchronous spikes
    # transmit at least 4 × 0.332 × exp(-sqrt(1.94)/5) > 1.
    spikes = row["spikes"]
    arrivals = {}
    for channel in range(4):
        base = 608 + 8 * channel
        motor = [(i, t) for i, t in spikes if base <= i < base + 8]
        if len({i for i, _ in motor}) != len(motor) or len({t for _, t in motor}) > 1:
            raise ValueError("repeated or asynchronous motor spikes")
        if len(motor) >= 4:
            arrivals[channel] = motor[0][1] + 200
    triggers = sorted((i - 675, t) for i, t in spikes if 675 <= i < 679)
    if triggers != sorted(arrivals.items()):
        raise ValueError("motor spikes do not account for actuators")
    expected = [
        (807 + 8 * side + j, arrivals[channel] + 400)
        for side, channel in enumerate(outputs)
        if channel in arrivals and not disconnected
        for j in range(8)
    ]
    if expected != sorted((i, t) for i, t in spikes if 807 <= i < 823):
        raise ValueError("missing, mistimed or spurious action copy")
    counts.update(actuators=len(triggers), copies=len(expected))
    return sorted(arrivals), sorted((i - 951, t) for i, t in spikes if 951 <= i < 983)


def exposure(world, job, counts):
    for step, (trial, scene) in enumerate(zip(world["exposure"], job["exposure"], strict=True)):
        active, observed = physical(trial, job["outputs"], False, counts)
        expected = [(i, 8101) for i in range(32)]
        if len(active) == 1 and active[0] in job["outputs"]:
            side = job["outputs"].index(active[0]) ^ scene["state"] ^ world["invert"]
            expected.extend((i, 10750 + 200 * (step % 4)) for i in job["senses"][side])
            counts["feedback"] += 1
        else:
            reason = "multiple" if len(active) > 1 else "disconnected" if active else "silent"
            counts[reason] += 1
        if observed != sorted(expected):
            raise ValueError("physical lamp response differs from the executed movement")
        counts["exposures"] += 1


def outcome(trial, job, label, arm, invert, counts):
    active, lamps = physical(trial, job["outputs"], arm == 31, counts)
    early = [i for i, t in lamps if t <= 10600]
    votes = [sum(i in bank for i in early) for bank in job["senses"]]
    clear = max(votes) >= 4 and abs(votes[1] - votes[0]) >= 2
    counts["probes"] += 1
    if label["kind"] == "absent":
        return not active, not active and not clear
    target = label["order"] ^ label["query"] ^ (job["seed"] % 2)
    moved = active == [job["outputs"][target]]
    lamp = target ^ label["state"] ^ invert
    return moved, moved and clear and votes.index(max(votes)) == lamp


def archived(path):
    with lzma.open(path) as source:
        yield from map(json.loads, source)


def match_training(reference, row, job, labels):
    original, previous = build(job["seed"])
    if reference["input_sha256"] != digest(original) or labels != previous:
        raise ValueError("unmatched reference inputs or labels")
    if job | {"probes": original["probes"]} != original:
        raise ValueError("changed training request or physical connections")
    for a, b in zip(original["probes"], job["probes"], strict=True):
        if a["cue"] == b["cue"] or a | {"cue": b["cue"]} != b:
            raise ValueError("only the question image should change")
    for key in ("seed", "framework", "engine", "deadline", "cells", "contacts", "training"):
        if reference[key] != row[key]:
            raise ValueError(("mismatched training or graph", key))
    for a, b in zip(reference["worlds"], row["worlds"], strict=True):
        if any(a[k] != b[k] for k in ("split", "invert", "exposure")):
            raise ValueError("different world or exposure trace")
        if [g["arm"] for g in a["groups"]] != [g["arm"] for g in b["groups"]]:
            raise ValueError("unmatched intervention IDs")


def audit(rows, estimates, *, transfer=False):
    counts = Counter(feedback=0, multiple=0, disconnected=0, silent=0)
    totals = Counter()
    seeds = range(33000, 33024)
    reference = archived(BASE / "coupled.jsonl.xz") if transfer else [None] * len(seeds)
    for seed, row, original in zip(seeds, rows, reference, strict=True):
        job, labels = build(seed, transfer=transfer)
        if transfer:
            match_training(original, row, job, labels)
            counts["matched_starts"] += 1
        if row["seed"] != seed or row["input_sha256"] != digest(job) or row["deadline"] != 10600:
            raise ValueError("wrong input, seed or deadline")
        paired = {}
        for world in row["worlds"]:
            exposure(world, job, counts)
            for group in world["groups"]:
                arm, invert = group["arm"], world["invert"]
                if arm & 1 != world["split"] or (arm, invert) in paired:
                    raise ValueError("duplicated world or incorrect tissue")
                paired[arm, invert] = [
                    outcome(trial, job, label, arm, invert, counts)
                    for trial, label in zip(group["tests"], labels, strict=True)
                ]
        if set(paired) != set(product(ARMS, (False, True))) or len(row["worlds"]) != 4:
            raise ValueError("missing or unexpected conditions")
        for arm in ARMS:
            for label, a, b in zip(labels, paired[arm, False], paired[arm, True], strict=True):
                for i, key in enumerate(("motor", "joint")):
                    totals[arm, label["kind"], key] += a[i] and b[i]
    for arm, kind, key in product(ARMS, (*KINDS, "present"), ("motor", "joint")):
        expected = estimates["counts"][str(arm)][kind]
        if kind == "present":
            totals[arm, kind, key] = sum(totals[arm, k, key] for k in ("clean", "weak", "late"))
        if totals[arm, kind, key] != expected[key] or expected["n"] != (
            1728 if kind == "present" else 576
        ):
            raise ValueError(("different paired count", arm, kind, key))
    return dict(counts, scores=len(totals))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path)
    parser.add_argument("estimates", nargs="?", type=Path)
    parser.add_argument(
        "--transfer",
        action="store_true",
        help="Audit new question views against the original histories",
    )
    args = parser.parse_args()
    name = "coupled-transfer" if args.transfer else "coupled"
    source = args.archive or BASE / f"{name}.jsonl.xz"
    report = args.estimates or BASE / f"{name}-estimates.json.gz"
    print(audit(archived(source), read(report), transfer=args.transfer))
