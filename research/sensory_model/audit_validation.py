"""Recompute the continuous reference from its spikes and check every loaded output."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import (
    classroom,
    input_bits,
    observed,
    panel,
    pictures,
)
from sensory_organization.temporal_replay import replay
from sensory_organization.trials import read


def result(events):
    code = events.get(7901, 0) >> 480
    action = events.get(8101, 0) >> 608
    votes = [((action >> (k * 8)) & 255).bit_count() for k in range(4)]
    if not sum(votes):
        state = "silent"
    elif votes.count(max(votes)) != 1:
        state = "tie"
    else:
        state = "active"
    return {
        "electrodes": [j for j in range(128) if (code >> j) & 1],
        "votes": votes,
        "motor": votes.index(max(votes)) if state == "active" else None,
        "state": state,
    }


def verify(row, totals):
    d = row["description"]
    v = d["spec"]["view"]
    seed = d["seed"]
    ports = list(range(4))
    random.Random(f"ports/{seed}").shuffle(ports)
    goals = dict(zip("imcx", ports, strict=True))
    worlds = [r["reference"]["response"] for r in row["records"]]
    if len(worlds) != 2 or any(
        ("regulator" in data["timed_visual"]) != d["spec"].get("regulator", False)
        for data in worlds
    ):
        raise ValueError("unexpected visual circuit")
    classroom("SS", list(panel(seed, True)), goals, worlds)
    pictures_here = {k: bits for (view, k), bits in pictures().items() if view == v}
    cases = Counter()
    for a, b in [*combinations("imcx", 2), ("r", "y")]:
        for q in "wg":
            cases[q + a + b] = 8
            cases[q + b + a] = 8
    for q in "wg":
        for k in "imcx":
            cases[q + k + "-"] = 1
            cases[q + "-" + k] = 1
    cases["---"] = 1
    book = {tuple(pictures_here[k] for k in letters): letters for letters in cases}
    if len(book) != len(cases):
        raise ValueError("ambiguous test image")
    flags = defaultdict(list)
    totals_row = Counter(
        dict.fromkeys(
            (
                "full",
                "novel",
                "passed",
                "motor",
                "routed",
                "untrained_choice",
                "present",
                "absent",
                "mismatch",
            ),
            0,
        )
    )
    for w, data in enumerate(worlds):
        totals.update(replay(data))
        count = Counter()
        for t, loaded in zip(data["tests"], row["records"][w]["loaded"], strict=True):
            emitted = observed(t)
            c = book[input_bits(emitted)]
            count[c] += 1
            totals["probes"] += 1
            totals_row["mismatch"] += loaded != result(emitted)
            if c == "---":
                if emitted or loaded != result({}):
                    raise ValueError("non-silent blank")
                continue
            key = c[1 + int((c[0] == "g") != bool(w))]
            exact = loaded["electrodes"] == [j for j in range(128) if pictures_here[key] & (1 << j)]
            if key in "ry":
                flags["transfer"].append(exact)
                totals_row["passed"] += exact
                totals_row["untrained_choice"] += loaded["state"] == "active"
                if "regulator" in data["timed_visual"]:
                    totals["untrained_" + loaded["state"]] += 1
            elif key == "-":
                totals_row["absent"] += loaded["state"] == "silent"
            elif "-" in c:
                totals_row["present"] += loaded["motor"] == goals[key]
            else:
                hit = loaded["motor"] == goals[key]
                flags[tuple(sorted(c[1:]))].append(hit)
                totals_row["motor"] += hit
                totals_row["routed"] += exact
        if cases != count:
            raise ValueError("incomplete or duplicated case")
    if len(flags) != 7 or any(len(group) != 64 for group in flags.values()):
        raise ValueError("wrong number of trials")
    totals_row["novel"] = int(all(flags.pop("transfer")))
    totals_row["full"] = sum(all(v) for v in flags.values())
    return dict(totals_row)


def audit(data, estimates, paired=False):
    totals = Counter()
    actual = {}
    starts = range(30640, 30664) if paired else range(30540, 30564)
    views = ("joint", "bold", "zoom2")
    todo = {
        (seed, prefix + v)
        for seed in starts
        for v in views
        for prefix in (("original-", "predict-") if paired else ("",))
    }
    for row in data:
        seed, v = (row["description"][k] for k in ("seed", "name"))
        todo.remove((seed, v))
        spec = row["description"]["spec"]
        if (
            spec.get("regulator", False) != v.startswith("predict-")
            or spec["view"] != v.split("-")[-1]
        ):
            raise ValueError("wrong assignment")
        actual.setdefault(str(seed), {})[v] = verify(row, totals)
    if todo or actual != estimates["starts"]:
        raise ValueError("invalid study summary")
    means = {
        v: {k: mean(r[v][k] for r in actual.values()) for k in values}
        for v, values in actual[str(starts[0])].items()
    }
    if means != estimates["means"]:
        raise ValueError("invalid assessment")
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument(
        "--paired", action="store_true", help="Check both architectures on starts 30640 to 30663"
    )
    a = p.parse_args()
    print(audit(read(a.archive), read(a.estimates), a.paired))
