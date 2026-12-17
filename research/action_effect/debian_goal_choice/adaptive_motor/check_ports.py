"""Verify cohort protocol, local branch isolation, and historical wire formats."""

import argparse
import json
import subprocess
from pathlib import Path

from .study import BINARY, MODES

TONIC = [[100, 0], [180, 2]]
SCOPED_MODES = ("field", "field_global", "field_raw")
BASE_INVENTORY = {
    2: (26_997, 87_952),
    3: (35_455, 121_752),
    4: (43_913, 155_552),
}


def cohorts(count):
    return [list(range(index, 8 * count, count)) for index in range(count)]


def init(groups, mode):
    return {"op": "init", "seed": 94621, "mode": mode, "motor_groups": groups}


def wire(binary, requests):
    messages = "".join(json.dumps(request) + "\n" for request in requests)
    return subprocess.run(
        [binary], input=messages.encode(), capture_output=True, check=True, timeout=30
    ).stdout


def check_proposal(row, groups):
    quorum = []
    for group in groups:
        spikes = {}
        for time, individual in sorted(row["spikes"]):
            if individual in group:
                spikes.setdefault(individual, time)
        quorum.append(sorted(spikes.values())[5] if len(spikes) >= 6 else None)
    reached = sorted((time, index) for index, time in enumerate(quorum) if time is not None)
    expected = "wait"
    if reached and (len(reached) == 1 or reached[1][0] - reached[0][0] >= 390):
        expected = reached[0][1]
    assert row["quorum_us"] == quorum and row["action"] == expected, row


def indexed_history(count, mode):
    groups = cohorts(count)
    proposal = {"op": "propose", "tonic": TONIC}
    probe = {"op": "probe", "tonic": TONIC}

    def feedback(port):
        return {"op": "feedback", "motor": port, "pulses": []}

    requests = [
        init(groups, mode), probe, proposal, feedback(count), feedback("a"), feedback(count - 1)
    ]
    for _ in range(5):
        requests.extend((proposal, feedback(count - 1)))
    requests.extend((probe, probe))
    for action in [*range(count), "wait"]:
        requests.extend((proposal, feedback(action)))
    return requests


def check_indexed(binary, count, mode):
    requests = indexed_history(count, mode)
    rows = [json.loads(line) for line in wire(binary, requests).splitlines()]
    assert len(rows) == len(requests)
    inventory = BASE_INVENTORY[count]
    if mode in SCOPED_MODES:
        inventory = inventory[0] + 64, inventory[1] + 384
    assert (rows[0]["cells"], rows[0]["contacts"]) == inventory, rows[0]
    for index, (request, reply) in enumerate(zip(requests, rows, strict=True)):
        expected = "error" if index in (3, 4) else request["op"]
        assert reply["op"] == expected, reply
        if reply["op"] in ("propose", "probe"):
            check_proposal(reply, cohorts(count))
        if reply["op"] == "feedback":
            action = request["motor"]
            expected = [] if action == "wait" or mode == "copy_off" else [[65_000, action]]
            assert reply["motor"] == action and reply["motor_copy"] == expected, reply
            assert not reply["native_effects"], reply
            assert ("tile_observations" in reply) == (mode in SCOPED_MODES), reply
    assert rows[16] == rows[17] and rows[16]["op"] == "probe", rows[16:18]
    learns = mode in ("local", "legacy", "late", "field_raw")
    assert sum(row["changes"] for row in rows[:16] if row["op"] == "propose") == (
        15 if learns else 0
    ), (count, mode)
    assert rows[16]["brakes"] == [0] * (count - 1) + [int(learns)], (count, mode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=BINARY)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--prior-indexed", type=Path)
    options = parser.parse_args()
    binary = options.binary.resolve()
    invalid = [
        cohorts(1),
        cohorts(5),
        [*cohorts(2), cohorts(2)[0]],
        [list(reversed(cohort)) for cohort in cohorts(2)],
    ]
    replies = wire(binary, [*(init(groups, "local") for groups in invalid), init(cohorts(2), "local")])
    assert [json.loads(line)["op"] for line in replies.splitlines()] == ["error"] * 4 + ["init"]
    for mode in (*MODES, *SCOPED_MODES):
        for count in (2, 3, 4):
            check_indexed(binary, count, mode)
        if options.prior_indexed:
            requests = indexed_history(4, mode)
            assert wire(binary, requests) == wire(options.prior_indexed.resolve(), requests), mode
        if options.baseline:
            requests = [
                request for index, request in enumerate(indexed_history(2, mode))
                if index not in (3, 4)
            ]
            requests[0]["motor_groups"] = dict(zip(("a", "b"), cohorts(2), strict=True))
            for request in requests:
                if isinstance(request.get("motor"), int):
                    request["motor"] = ("a", "b")[request["motor"]]
            assert wire(binary, requests) == wire(options.baseline.resolve(), requests), mode
    print("verified 24 indexed histories including isolated local learning and matched inventories")
    if options.baseline:
        print("all eight historical named wire transcripts are byte-identical")
    if options.prior_indexed:
        print("all eight four-cohort transcripts are byte-identical before and after the protocol fix")


if __name__ == "__main__":
    main()
