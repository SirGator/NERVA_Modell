"""Exploratory polarity and time controls after observing the loss of directed paths."""

import json
from argparse import ArgumentParser
from collections import Counter
from itertools import groupby
from math import comb
from pathlib import Path
from statistics import median

from sensory_organization.trials import read, write

from . import audit_visual_growth as growth
from .cohort import batches, records
from .region_paths import analyze
from .visual_growth import ARCHIVE

ESTIMATES = ARCHIVE.with_name("region-turnover.json.gz")
STEPS = (300, 400, 2000)


def missed(total, kept, per_cell=4):
    """Probability of missing all slots of one cell in an exchangeable sample without replacement."""
    if not 0 <= kept <= total or not 0 <= per_cell <= total:
        raise ValueError("invalid contact budget")
    return comb(total - kept, per_cell) / comb(total, per_cell)


def one(data):
    initial = growth.links(data["initial"])
    active = {i: (e["source"], e["target"]) for i, e in initial.items()}
    inh = {c["id"] for c in data["initial"]["cells"] if c["inhibitory"]}
    exc = set(growth.CELLS) - inh
    if len(inh) != 51 or Counter(u for u, _ in active.values()) != {u: 4 for u in growth.CELLS}:
        raise ValueError("initial graph outside the comparison")
    protected = {i for i, (u, v) in active.items() if u in inh}
    formed = set()
    events = {
        50 * (int(i) + 1): list(items) for i, items in groupby(data["events"], lambda e: e["step"])
    }
    result = {}
    for t in range(100, 2001, 100):
        for event in events.get(t, ()):
            k = int(event["synapse"])
            if event["event"] == "formed":
                formed.add(k)
                active[k] = (int(event["source"]), int(event["target"]))
            else:
                u, _ = active.pop(k)
                if u in inh:
                    raise ValueError("an inhibitory source lost a contact")
        if t not in STEPS:
            continue
        old = {i: a for i, a in active.items() if i in initial}
        new = {i: a for i, a in active.items() if i in formed}
        kept = len(old) - len(protected)
        eligible = exc - {u for u, v in new.values()}
        empty = eligible - {u for u, v in old.values()}
        reach = analyze([growth.CELLS], active.values(), None)
        if reach["no_out"] != len(empty) or not protected <= old.keys():
            raise ValueError("source count or polarity inconsistent")
        additions_i = sum(u in inh for u, v in new.values())
        entry = {
            "contacts": len(active),
            "old_e": kept,
            "old_i": len(protected),
            "new_e": len(new) - additions_i,
            "new_i": additions_i,
            "no_out_e": len(empty),
            "no_new_e": len(eligible),
            "exchangeable_no_out_e": len(eligible) * missed(4 * len(exc), kept),
            "reachable": reach["reachable"],
            "largest_scc": reach["largest_scc"],
        }
        if t == 2000:
            entry["old_only_reachable"] = analyze([growth.CELLS], old.values(), None)["reachable"]
            entry["e_only_reachable"] = analyze(
                [sorted(exc)], ((u, v) for u, v in active.values() if u in exc and v in exc), None
            )["reachable"]
            entry["motor_spikes"] = data["report"]["motor_spikes"]
            entry["last_five_motor_spikes"] = sum(
                int(x["motor_spikes"]) for x in data["trace"][-5:]
            )
        result[str(t)] = entry
    if active != {i: (e["source"], e["target"]) for i, e in growth.links(data["final"]).items()}:
        raise ValueError("inconsistent endpoint")
    return result


def evaluate(source):
    out = {}
    for n, (s, rows) in zip(growth.SEEDS, batches(records(source)), strict=True):
        if s != n:
            raise ValueError("wrong start")
        growth.trial(s, rows)
        out[str(s)] = {k: one(row["records"]) for k, row in zip(growth.NAMES, rows, strict=True)}
    return out


def describe(starts):
    for k in growth.NAMES:
        for t in STEPS:
            rows = [r[k][str(t)] for r in starts.values()]
            print(k, t, json.dumps({j: median(r[j] for r in rows) for j in rows[0]}))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, default=ARCHIVE)
    p.add_argument("--estimates", type=Path, default=ESTIMATES)
    p.add_argument("--record", action="store_true")
    args = p.parse_args()
    starts = evaluate(args.archive)
    if args.record:
        write(args.estimates, starts)
    elif read(args.estimates) != starts:
        raise ValueError("different turnover estimates")
    describe(starts)
