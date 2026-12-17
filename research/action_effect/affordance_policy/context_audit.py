"""Observe which physical states single native features or feature pairs separate."""

import argparse
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from . import study


SEEDS = (94641, 94642)


def footprint(binary, seed, tonic):
    with TemporaryDirectory(prefix="nerva-read-features-") as temp, Popen([binary], stdin=PIPE, stdout=PIPE, cwd=temp) as proc:
        def request(kind, **kwargs):
            answer = exchange(proc, {"op": kind, **kwargs})
            require(answer["op"] == kind, f"unexpected {kind} reply")
            return answer

        _, observer = study.native_policy(request, seed, "frozen")
        states = {}
        for before in sorted(tonic):
            reply = request("probe", tonic=tonic[before])
            require(reply["feature_count"] == len(reply["features"]) and reply["opportunity"] == 1,
                    "mutating or inconsistent context observation")
            require(len(set(reply["features"])) == len(reply["features"]), "repeated binary feature")
            states[before] = reply["features"]
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native observer failed")
    return states


def union(masks):
    pooled = 0
    for mask in masks:
        pooled |= mask
    return pooled


def analyze(codes, transitions):
    images = sorted(codes)
    representations = defaultdict(int)
    for bit, before in enumerate(images):
        for feature in codes[before]:
            representations[feature] |= 1 << bit
    singles = set(representations.values())
    paired = singles | {a & b for a, b in combinations(singles, 2) if a & b}
    outcomes = []
    for action in study.ACTIONS:
        needs_brake = union(1 << i for i, before in enumerate(images) if transitions[before, action][0] == before)
        can_stop = lambda expressions: union(mask for mask in expressions if mask & ~needs_brake == 0).bit_count()
        outcomes.append({"action": action, "ineffective": needs_brake.bit_count(),
                         "safe_single_union": can_stop(singles), "safe_pair_or_single_union": can_stop(paired)})
    pairs = [len(a & b) / len(a | b) for a,b in combinations(map(set, codes.values()), 2) if a or b]
    return {"states":len(images), "distinct_binary_contexts":len({tuple(v) for v in codes.values()}),
            "activity_masks":len(singles), "feature_ids":len(representations),
            "max_jaccard":max(pairs), "children":outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    binary = args.binary.resolve()
    _, tonic, transitions = study.load_fixture()
    observations = []
    for seed in SEEDS:
        codes = footprint(binary, seed, tonic)
        observations.append({"seed":seed, "fingerprint":runner.digest(codes), **analyze(codes, transitions)})
    answer = {"host":checksum(binary), "corpus":checksum(study.CORPUS), "results":observations}
    destination = study.RESULTS / "context_audit.json"
    if args.record:
        require(not destination.exists(), "record would replace an earlier audit")
        runner.save(destination, answer)
    else:
        previous = runner.load(destination)
        require(previous["corpus"] == answer["corpus"] and previous["results"] == answer["results"], "context comparison changed")
    print(answer["results"])


if __name__ == "__main__":
    main()
