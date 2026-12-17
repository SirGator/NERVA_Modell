"""Optional future continuous-choice replay. Separate output, no change to the fork protocol."""

import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from random import Random

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from . import fixture, study
from .analysis import action, verify_receipt


ARMS = ("learned", "cut", "frozen", "uniform")
KEYS = fixture.KEYS


def experience(seed, ports, original):
    _, tonic, transitions = original
    for image, key in fixture.archive.schedule(seed, tonic):
        yield {"op": "experience", "motor": ports.index(key), "tonic": tonic[image],
               "pulses": transitions[image, key][1]}


def steps(seed, arm, view, n, data, request=None):
    """The measured scene, only the chosen motor and its physical effect advance the state."""
    original = data[0]["original"]
    scene, tonic, transitions = data[0][view]
    ports = study.binding(seed)
    rng = Random(seed ^ 0x6E34BA18)
    history, training = [], []
    init = None
    if arm != "uniform":
        init = request({"op": "init", "seed": seed, "learning": arm != "frozen", "relay": arm != "cut",
                        "ports": 4})
        for payload in experience(seed, ports, original):
            reply = request(payload)
            verify_receipt(payload, reply, len(training) + 1, arm == "frozen")
            training.append([runner.digest(payload), runner.digest(reply)])
    for step in range(1, n + 1):
        proposal = receipt = None
        if arm == "uniform":
            key = rng.choice(KEYS)
        else:
            proposal = request({"op": "propose", "tonic": tonic[scene]})
            require(proposal["opportunity"] == len(training) + step, "opportunity count changed")
            winner = action(proposal)
            key = "wait" if winner == "wait" else ports[winner]
        destination, pulses = (scene, []) if key == "wait" else transitions[scene, key]
        if arm != "uniform":
            receipt = request({"op": "feedback", "motor": winner, "pulses": pulses})
        history.append({"step": step, "before": scene, "key": key, "after": destination,
                        "signal": runner.digest(pulses), "proposal": proposal, "receipt": receipt})
        scene = destination
    return {"seed": seed, "arm": arm, "view": view, "init": init, "training": training, "steps": history}


def score(record, n, data):
    """Validate the entire autonomous trajectory, including repeats, failures and waits."""
    seed, arm, view = (record[k] for k in ("seed", "arm", "view"))
    ports = study.binding(seed)
    rng = Random(seed ^ 0x6E34BA18)
    scene, _, transitions = data[0][view]
    require(len(record["steps"]) == n and n > 0, "missing or empty sequence")
    if arm == "uniform":
        require(not record["training"] and record["init"] is None, "invalid random control")
    else:
        expected = [runner.digest(p) for p in experience(seed, ports, data[0]["original"])]
        require([digest for digest, _ in record["training"]] == expected, "warmup differs")
    prior = previous_key = None
    seen, visited, totals = {scene}, set(), Counter()
    for i, row in enumerate(record["steps"], 1):
        if arm == "uniform":
            key = rng.choice(KEYS)
            require(row["receipt"] is None and row["proposal"] is None, "unexpected random motor output")
        else:
            winner = action(row["proposal"])
            key = "wait" if winner == "wait" else ports[winner]
            require(row["proposal"]["opportunity"] == len(record["training"]) + i,
                    "inconsistent autonomous opportunity")
        destination, pulses = (scene, []) if key == "wait" else transitions[scene, key]
        if arm != "uniform":
            verify_receipt({"op": "feedback", "motor": winner, "pulses": pulses},
                           row["receipt"], len(record["training"]) + i, arm == "frozen")
        require((row["step"], row["before"], row["key"], row["after"], row["signal"]) ==
                (i, scene, key, destination, runner.digest(pulses)), "nonphysical trajectory")
        moved = destination != scene
        totals.update(effective=int(moved), wait=int(key == "wait"), inactive=int(key != "wait" and not moved),
                      immediate_return=int(moved and destination == prior),
                      productive_repeat=int(moved and prior != scene and previous_key == key and destination != prior))
        if moved:
            visited.add((scene, destination))
            seen.add(destination)
        prior, scene, previous_key = scene, destination, key
    return {"seed": seed, "arm": arm, "view": view, "n": n, "states": len(seen),
            "edges": len(visited), **totals}


def run(seed, view, n, binary, data):
    records = []
    for arm in ARMS:
        if arm == "uniform":
            records.append(steps(seed, arm, view, n, data))
        else:
            with study.host(binary) as request:
                records.append(steps(seed, arm, view, n, data, request))
    return records


def verify(bundle, seed, view, n, data):
    require(bundle["sources"] == study.sources() and bundle["loop"] == checksum(Path(__file__)),
            "loop sources changed")
    require([(r["arm"], r["seed"], r["view"]) for r in bundle["records"]] ==
            list(product(ARMS, (seed,), (view,))), "unmatched arms")
    return [score(r, n, data) for r in bundle["records"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify", "replay"))
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--view", choices=fixture.VIEWS, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--steps", type=int, default=64)
    args = parser.parse_args()
    require(args.steps > 0 and args.seed not in fixture.SEEDS and
            not args.output.resolve().is_relative_to(fixture.LAB.parent),
            "use separate future seeds and external output")
    data = fixture.fixtures()
    if args.command == "record":
        require(not args.output.exists(), "preserve existing loop")
        binary = args.binary.resolve(strict=True)
        bundle = {"sources": study.sources(), "loop": checksum(Path(__file__)), "binary": checksum(binary),
                  "records": run(args.seed, args.view, args.steps, binary, data)}
        verify(bundle, args.seed, args.view, args.steps, data)
        args.output.parent.mkdir(exist_ok=True, parents=True)
        runner.save(args.output, bundle)
    else:
        bundle = runner.load(args.output)
    print(verify(bundle, args.seed, args.view, args.steps, data))
    if args.command == "replay":
        binary = args.binary.resolve(strict=True)
        require(checksum(binary) == bundle["binary"], "binary changed")
        require(run(args.seed, args.view, args.steps, binary, data) == bundle["records"],
                "closed-loop trajectory changed")


if __name__ == "__main__":
    main()
