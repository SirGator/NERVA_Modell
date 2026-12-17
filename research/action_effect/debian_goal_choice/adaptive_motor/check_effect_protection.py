"""Verify optional protection and a read-only motor-brake cut in the native host."""

import argparse
import json
from pathlib import Path

from .check_ports import cohorts, init, wire
from .study import BINARY, stimuli

A = [[100, 0], [180, 2]]
B = [[120, 48], [210, 50]]
STRATEGIES = ("standard", "strong_depression", "local_reserve")


def scenario(effect, protection, intervention=False):
    requests = [init(cohorts(2), "local") | {"effect_protection": protection}]
    receipts = {}
    probes = {}

    def experience(tonic, active, delivered, name=None):
        requests.append({"op": "propose", "tonic": tonic})
        if name is not None:
            receipts[name] = len(requests)
        requests.append({
            "op": "feedback",
            "motor": 1 if active else "wait",
            "pulses": effect if delivered else [],
        })

    def probe(name, tonic=A, cut=False):
        probes[name] = len(requests)
        request = {"op": "probe", "tonic": tonic}
        if cut:
            request["cut_brakes"] = True
        requests.append(request)

    for i in range(5):
        experience(A, True, False, f"initial_miss_{i}")
    probe("before_cut")
    if intervention:
        probe("cut", cut=True)
    probe("after_cut")

    experience(A, True, True, "single_confirmation")
    experience(A, False, False)
    probe("after_single_confirmation")
    for i in range(6):
        experience(A, True, True, f"confirmation_{i}")
        experience(B, True, False, f"independent_miss_{i}")
    probe("protected_a")
    probe("independent_b", B)

    for i in range(8):
        experience(A, True, False, f"contradiction_{i}")
        probe(f"after_miss_{i}")
    for i in range(7):
        experience(A, True, True, f"remapped_confirmation_{i}")
    probe("remapped_a")
    probe("retained_b", B)
    return requests, receipts, probes


def check(binary, effect, protection):
    requests, receipts, probes = scenario(effect, protection, intervention=True)
    lines = wire(binary, requests).splitlines(keepends=True)
    rows = [json.loads(line) for line in lines]
    assert len(rows) == len(requests)
    assert all(request["op"] == row["op"] for request, row in zip(requests, rows, strict=True))
    for name, response in receipts.items():
        delivered = "confirmation" in name
        assert bool(rows[response]["observations"]) == delivered, name
        assert rows[response]["motor_copy"] == [[65_000, 1]], name
    outcomes = {name: rows[index] for name, index in probes.items()}

    cut = probes["cut"]
    assert b"".join([*lines[:cut], *lines[cut + 1:]]) == wire(
        binary, scenario(effect, protection)[0]
    )
    ordinary = outcomes["before_cut"]
    intervention = outcomes["cut"]
    assert ordinary == outcomes["after_cut"]
    assert ordinary["brakes"] == intervention["brakes"] == [0, 1]
    assert ordinary["features"] == intervention["features"]
    assert ordinary["spikes"] != intervention["spikes"]

    # Both contexts use the same physical action. Only A receives the effect.
    for stage in ("protected_a", "remapped_a"):
        assert outcomes[stage]["brakes"] == [0, 0], (protection, stage)
    for stage in ("independent_b", "after_miss_7", "retained_b"):
        assert outcomes[stage]["brakes"] == [0, 1], (protection, stage)
    protected = protection == "local_reserve"
    for i in range(3):
        assert outcomes[f"after_miss_{i}"]["changes"] == (0 if protected else 3), protection
    assert outcomes["after_miss_3"]["changes"] == 3, protection
    return rows[0], outcomes["after_single_confirmation"]["brakes"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=BINARY)
    binary = parser.parse_args().binary.resolve()
    effect = stimuli()[0]["pattern", "a", "b"][1]
    runs = {protection: check(binary, effect, protection) for protection in STRATEGIES}
    assert all(inventory == runs["standard"][0] for inventory, _ in runs.values())
    assert runs["standard"][1] == runs["local_reserve"][1] == [0, 1]
    assert runs["strong_depression"][1] == [0, 0]
    print("verified both protections, brake-cut isolation, and matched native remapping")


if __name__ == "__main__":
    main()
