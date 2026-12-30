"""Reconstruct the outcomes directly from recorded pulses, independently of probe order."""

import json
import random
from argparse import ArgumentParser
from collections import Counter
from itertools import permutations
from pathlib import Path

from sensory_organization.audit_temporal import (
    action,
    classroom,
    input_bits,
    observed,
    panel,
    pictures,
)
from sensory_organization.temporal_replay import replay
from sensory_organization.trials import read

from .cohort import records

VIEWS = ("zoom2", "joint", "bold")
MASK = (1 << 128) - 1


def trials(seed):
    # Rebuild from the raw image masks. Every probe must be uniquely
    # identifiable from its three pulse trains without any task label.
    book = pictures()
    out = {}
    for view in VIEWS:
        thin = {}
        for key in "imcx":
            active = [i for i in range(128) if book[view, key] >> i & 1]
            rng = random.Random(f"basal-mask/{seed}/{view}/{key}")
            thin[key] = sum(1 << j for j in rng.sample(active, 18))
        for q in "wg":
            cue = book[view, q]
            for k in "imcx":
                out[cue, book[view, k], 0] = (q, (k, None))
                out[cue, 0, book[view, k]] = (q, (None, k))
            for i, j in permutations("imcx", 2):
                for left, right in (
                    (book[view, i], book[view, j]),
                    (thin[i], book[view, j]),
                    (book[view, i], thin[j]),
                ):
                    out[cue, left, right] = (q, (i, j))
    if len(out) != 264:
        raise ValueError("ambiguous probe panel")
    return out


def summarize(run, expected, ports, world):
    counts = {}
    for t in run["tests"][:-1]:
        event = observed(t)
        prompt = input_bits(event)
        if prompt not in expected:
            raise ValueError("duplicate or unrecognized visual trial")
        question, letters = expected.pop(prompt)
        slot = int((question == "g") != bool(world))
        target = ports.get(letters[slot])
        rival = ports.get(letters[1 - slot])
        signal = prompt[1 + slot]
        if target is None:
            key = "empty"
        elif rival is None:
            key = "single"
        elif signal.bit_count() == 18:
            key = "weak_target"
        elif prompt[2 - slot].bit_count() == 18:
            key = "weak_other"
        else:
            key = "double"
        chosen = action(event)
        delivered = (event.get(7901, 0) >> 480) & MASK
        item = counts.setdefault(key, Counter())
        item["trials"] += 1
        item["correct"] += chosen == target
        item["silent"] += chosen is None
        item["tie"] += chosen == -1
        item["hit"] += chosen is not None and chosen == target
        item["wrong"] += chosen not in (None, -1, target)
        item["rival"] += chosen is not None and chosen == rival
        item["exact"] += delivered == signal
        item["extra"] += bool(delivered & ~signal)
    if expected or run["tests"][-1]["events"]:
        raise ValueError("missing probe or black control response")
    return counts


def suppression(active, zero, seed, ports):
    """Post hoc check for removal versus creation of spikes in the primary arm."""
    data = Counter()
    book = trials(seed)
    for w, (on, off) in enumerate(zip(active, zero, strict=True)):
        for a, b in zip(on["tests"][:-1], off["tests"][:-1], strict=True):
            x, y = observed(a), observed(b)
            prompt = input_bits(x)
            if prompt != input_bits(y):
                raise ValueError("unmatched primary pair")
            question, letters = book[prompt]
            which = int((question == "g") != bool(w))
            goal = prompt[1 + which]
            if goal.bit_count() != 18 or prompt[2 - which].bit_count() != 24:
                continue
            data["pairs"] += 1
            for name, start, end in (
                ("upstream", 0, 224),
                ("relay", 224, 480),
                ("field", 480, 608),
                ("motor", 608, 640),
            ):
                area = ((1 << end) - 1) ^ ((1 << start) - 1)
                diff = any((x.get(t, 0) ^ y.get(t, 0)) & area for t in x.keys() | y.keys())
                data[name + "_different"] += diff
                data[name + "_added"] += any(x[t] & ~y.get(t, 0) & area for t in x)
            hit = ports[letters[which]]
            data["gain"] += action(x) == hit and action(y) != hit
            data["loss"] += action(x) != hit and action(y) == hit
            if action(x) == -1:
                # Check whether ambiguous choices arise from saturating a motor group.
                peak = max((x[8101] >> (608 + 8 * i) & 255).bit_count() for i in range(4))
                data[f"tie_at_{peak}"] += 1
            exact = (x.get(7901, 0) >> 480) & MASK == goal
            data["exact_but_wrong"] += exact and action(x) != hit
            data["exact_but_tie"] += exact and action(x) == -1
    return data


def audit(rows, estimates):
    results = {}
    counts = Counter()
    primary = {}
    for row in rows:
        meta = row["description"]
        seed, arm = meta["seed"], meta["name"]
        names = list(range(4))
        random.Random(f"ports/{seed}").shuffle(names)
        ports = dict(zip("imcx", names, strict=True))
        worlds = [a["response"] for a in row["records"]]
        if arm == "opposite":
            primary[seed] = worlds
        if arm == "zero":
            counts.update(suppression(primary.pop(seed), worlds, seed, ports))
        classroom("SS", list(panel(seed, True)), ports, worlds)
        total = {}
        for world, run in zip(range(2), worlds, strict=True):
            counts.update(replay(run))
            for name, out in summarize(run, trials(seed), ports, world).items():
                total.setdefault(name, Counter()).update(out)
        pair = results.setdefault(str(seed), {})
        if arm in pair:
            raise ValueError("duplicated start and arm")
        pair[arm] = total
    if (
        len(results) != 24
        or sum(map(len, results.values())) != 144
        or results != estimates["starts"]
    ):
        raise ValueError("unmatched start table")
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(records(args.archive), read(args.estimates))))
