"""Audit the four-way interaction contrast in the archived two-world lamp experiment."""

import gzip
import json
from argparse import ArgumentParser
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from math import comb
from pathlib import Path

from sensory_organization import forecast as task

ARCHIVE = Path(__file__).resolve().parents[1] / "sensory_organization/results/effects.json.gz"
EXPECTED = "d0379b1019563f640c12ff1296a6ff42492e288632b94d7f43e71174e729fdea"
SEEDS = range(30040, 30072)
ARMS = (
    "bundle",
    "gain",
    "mix1",
    "mix2",
    "mix3",
    "one",
    "four",
    "scrambled",
    "frozen",
    "late",
    "no_context",
    "no_feedback",
)


def families():
    """Decode just one family at a time from the pinned compact JSON array."""
    raw = ARCHIVE.read_bytes()
    if sha256(raw).hexdigest() != EXPECTED:
        raise ValueError("unexpected two-world experiment")
    text = gzip.decompress(raw).decode()
    decoder = json.JSONDecoder()
    pos = 1
    while True:
        row, pos = decoder.raw_decode(text, pos)
        yield row
        if text[pos] == "]":
            break
        if text[pos] != ",":
            raise ValueError("invalid experiment array")
        pos += 1


def classify(panels):
    """The two panels list (correct, incorrect) counts before feedback for all four pairs."""
    if len(panels) != 2 or any(len(p) != 4 for p in panels):
        raise ValueError("two worlds times four conditions required")
    if any(type(n) is not int or not 0 <= n <= 16 for p in panels for pair in p for n in pair):
        raise ValueError("invalid number of active lamp cells")
    margins = [[good - bad for good, bad in p] for p in panels]
    # Summing the four oriented margins gives the signed interaction contrast.
    result = Counter(
        contrast=all(sum(p) >= 8 for p in margins),
        no_loss=all(m >= 0 for p in margins for m in p),
        unique=all(m > 0 for p in margins for m in p),
        margin=all(m >= 2 for p in margins for m in p),
        complete=all(a >= 4 and a >= b + 2 for p in panels for a, b in p),
    )
    ties = result["no_loss"] and not result["unique"]
    result["silent_tie"] = int(ties and any((a, b) == (0, 0) for p in panels for a, b in p))
    result["active_tie"] = int(ties) - result["silent_tie"]
    if not (
        result["complete"] <= result["margin"] <= result["contrast"]
        and result["margin"] <= result["unique"] <= result["no_loss"]
    ):
        raise ValueError("necessary condition violated")
    return result


def view(batches, offset, swap, senses, delay):
    counts = Counter(views=1)
    panels = [[], []]
    relay = defaultdict(set)
    observed = {}
    for j in range(offset, offset + 4):
        action = ((j // 2) % 2) ^ swap
        pair = [batch[j] for batch in batches]
        if any(frame["action"] != action for frame in pair):
            continue
        counts["actions"] += 1
        (trigger,) = [t for i, t in pair[0]["before"] if task.ACTUATORS <= i < task.STATE]
        counts["aligned"] += trigger + delay + 400 == 1 + 1790
        correct = True
        for world, frame in enumerate(pair):
            expected = action ^ (j % 2) ^ world
            if frame["lamp"] != expected:
                raise ValueError("incorrect action-context assignment")
            trace = tuple(
                (i, t)
                for i, t in frame["before"]
                if task.RELAY <= i < task.SENSE and t + 350 <= task.DEADLINE
            )
            key = world, trace
            votes = task.signal(frame, senses)
            if observed.setdefault(key, votes) != votes:
                raise ValueError("same relay input, different lamp response")
            if world == 0:
                relay[expected].add(trace)
            panels[world].append((votes[expected], votes[1 - expected]))
            correct &= task.prediction(frame, senses) == expected
        counts["pairs"] += correct
    if counts["actions"] == 4:
        counts["policy"] += 1
        counts.update(classify(panels))
        counts["separated"] += not bool(relay[0] & relay[1])
    if bool(counts["complete"]) != (counts["pairs"] == 4):
        raise ValueError("four-way result disagrees with native scorer")
    return counts


def audit():
    observed = set()
    results = defaultdict(Counter)
    for row in families():
        meta = row["description"]
        seed, name, spec = meta["seed"], meta["name"], meta["spec"]
        group, swap = name.rsplit("-", 1)
        if int(swap) != spec["swap"] or (seed, name) in observed:
            raise ValueError("duplicate or misassigned family")
        observed.add((seed, name))
        worlds = task.check_family(seed, spec, row["records"])
        senses = task.build(seed, 0, spec)["forecast"]["senses"]
        for delay in (400, 10400):
            batches = [world[delay] for world in worlds]
            for label, start in (("seen", 0), ("new", 12)):
                for offset in range(start, start + 12, 4):
                    results[group, label, delay, seed].update(
                        view(batches, offset, int(swap), senses, delay)
                    )
    if observed != {(s, f"{arm}-{i}") for s in SEEDS for arm in ARMS for i in (0, 1)}:
        raise ValueError("incomplete study")
    return results


def expansion(k):
    """Fixed budget, k distinct inputs per coincidence cell, independent draws across cells."""
    cells = 512 // k
    q = Fraction(2 * (comb(12, k) - comb(10, k)), comb(32, k))
    return cells, cells * q, (1 - q) ** cells


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--starts", action="store_true", help="also print each start separately")
    parser.add_argument(
        "--expansion", action="store_true", help="only compute the analytic toy model"
    )
    args = parser.parse_args()
    if args.expansion:
        print("inputs cells expected_different probability_identical")
        for k in (1, 2, 4, 8):
            cells, expected, identical = expansion(k)
            print(k, cells, float(expected), float(identical))
        return
    results = audit()
    fields = (
        "views",
        "actions",
        "aligned",
        "pairs",
        "policy",
        "separated",
        "contrast",
        "no_loss",
        "silent_tie",
        "active_tie",
        "unique",
        "margin",
        "complete",
    )
    print("arm view delay_us seed", *fields, "successful_seeds")
    for group in ARMS:
        for label in ("seen", "new"):
            for delay in (400, 10400):
                totals = Counter()
                successes = 0
                for seed in SEEDS:
                    row = results[group, label, delay, seed]
                    totals.update(row)
                    successes += row["complete"] > 0
                    if args.starts:
                        print(
                            group,
                            label,
                            delay,
                            seed,
                            *(row[f] for f in fields),
                            int(row["complete"] > 0),
                        )
                print(group, label, delay, "all", *(totals[f] for f in fields), successes)


if __name__ == "__main__":
    main()
