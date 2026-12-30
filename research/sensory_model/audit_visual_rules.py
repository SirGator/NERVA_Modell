"""Independently audit rule selection, local tags and every visual frame before and after the pause."""

import json
import subprocess
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

from sensory_organization.trials import digest, encode, read

from . import audit_visual_placement as base
from .cohort import batches, records

SEEDS = range(31650, 31674)
RULES = ("Automatic", "Pair", "Three")


def job(seed, k, active, rule):
    return base.job(seed, k) | {
        "neuromodulation": active,
        "rule": rule,
        "rule_probes": list(range(49)),
    }


def clock(trials, rates, start, counts):
    for i, (trial, n) in enumerate(zip(trials, rates, strict=True)):
        t = start + 50000 * i
        if (
            trial["input"] != n
            or trial["start"] != t
            or trial["end"] != t + 49999
            or trial["updates"] < 0
            or trial["keys"] != base.keys(trial["motor"])
        ):
            raise ValueError("unmatched frame, response or update count")
        for field, lo, hi in (("motor", 0, 105), ("core", 768, 1024)):
            events = trial[field]
            if any(not lo <= c < hi or not t <= at < t + 50000 for c, at in events) or len(
                {(c, at) for c, at in events}
            ) != len(events):
                raise ValueError("invalid or duplicate impulse")
            counts[field] += len(events)
        counts["windows"] += 1


def local_state(d, end):
    tags = set()
    signals = set()
    for i, v, t in d["tags"]:
        if (
            i in tags
            or not 0 <= i < 4936
            or t is None
            or not 1 <= t <= end
            or not 0 < abs(base.decode(v)) <= 10
        ):
            raise ValueError("incorrect tag, contact or time")
        tags.add(i)
    for i, v in d["signals"]:
        if i in signals or not 768 <= i < 1024 or not 0 < abs(base.decode(v)) <= 4:
            raise ValueError("incorrect learning signal")
        signals.add(i)
    return tags


def summarize(z, task, counters):
    a = z["assay"]
    cfg = z["config"]
    graph = base.validate_graph(z["graph"])
    k = task["architecture"]
    if (
        cfg["seed"] != task["seed"]
        or z["seed"] != task["seed"]
        or z["architecture"] != k
        or cfg["architecture"] != k
        or cfg["neuromodulation"] != task["neuromodulation"]
        or z["rule"] != task["rule"]
        or any(cfg[key] for key in ("homeostasis", "feedback", "development"))
        or not cfg["learning"]
        or cfg["keyboard"] != "Full"
        or cfg["kind"] != "Recurrent"
        or z["sensor"]
        != {"mode": "Rgb", "resolution": 16, "coding": "Deterministic", "max_rate_hz": 120.0}
        or (z["rule"] != "Automatic" and a["rule"] != z["rule"])
    ):
        raise ValueError("changed visual model or explicit learning rule")
    rates, tests = base.sensor_trains(task)
    clock(a["history"], rates, 1, counters)
    tags = local_state(a, 2500000)
    if a["rule"] == "Pair" and tags or (not task["neuromodulation"] and a["signals"]):
        raise ValueError("unexpected tags or applied signals")
    kept = a["kept"]
    cleared = a["cleared"]
    panels = []
    impulses = 0
    for d, clears in ((kept, 0), (cleared, len(tags))):
        if d["cleared"] != clears:
            raise ValueError("incorrect intervention count")
        clock(d["rest"], [0] * 10, 2500001, counters)
        local_state(d, 3000000)
        impulses += sum(len(s["motor"]) + len(s["core"]) + s["input"] for s in d["rest"])
        panels.append(base.panel(d["trials"], tests, 600, counters))
    weights = np.array(
        [z["initial"], a["last_frame"], a["weights"], kept["weights"], cleared["weights"]],
        dtype="<u4",
    )
    if weights.shape != (5, 4936) or not np.all(
        (weights.view("<f4") >= 0) & (weights.view("<f4") <= 2)
    ):
        raise ValueError("incorrect weight table")
    initial, before, after, normal, removed = weights
    early = initial != after
    late = after != normal
    counters["weights"] += int(weights.size)
    counters["networks"] += 1
    counts = {
        "three": int(a["rule"] == "Three"),
        "practice_updates": sum(q["updates"] for q in a["history"]),
        "changed": int(early.sum()),
        "first_dark": int((before != after).sum()),
        "tags": len(tags),
        "signals": len(a["signals"]),
        "rest_updates": sum(q["updates"] for q in kept["rest"]),
        "rest": int(late.sum()),
        "rest_untagged": len(set(np.flatnonzero(late)) - tags),
        "rest_cleared": int((after != removed).sum()),
        "rest_effect": int((normal != removed).sum()),
        "rest_signals": int(kept["signals"] != cleared["signals"]),
        "rest_spikes": impulses,
    }
    for path, groups in graph.items():
        ids = [j for group in groups.values() for j in group]
        counts["practice_" + path] = int(early[ids].sum())
        counts["rest_" + path] = int(late[ids].sum())
    counts.update(base.differences(*panels))
    return counts


def group(items, n, counts, binary=None):
    rows = {}
    assays = {}
    references = {}
    for (profile, active, rule), row in zip(
        product(base.NAMES, (False, True), RULES), items, strict=True
    ):
        task = job(n, profile, active, rule)
        label = "_".join((profile, ("off", "on")[active], rule.lower()))
        info = row["description"]
        data = row["records"]
        if (
            data["request"] != digest(task)
            or info["seed"] != n
            or info["name"] != label
            or info["spec"]
            != {k: task[k] for k in ("architecture", "neuromodulation", "rule", "rule_probes")}
        ):
            raise ValueError("different images, timing or rule")
        z = data["response"]
        if binary is not None:
            if json.loads(subprocess.check_output([binary], input=encode(task))) != z:
                raise ValueError("different native responses")
            counts["identical_replays"] += 1
        rows[label] = summarize(z, task, counts)
        if references.setdefault(profile, (z["initial"], z["graph"])) != (z["initial"], z["graph"]):
            raise ValueError("different initial projections")
        assays[label] = z["assay"]
    for k in ("cortical_off", "cortical_on", "hippocampal_off", "hippocampal_on"):
        automatic = k + "_automatic"
        reference = k + ("_pair" if k == "cortical_off" else "_three")
        rows[automatic]["matched"] = int(assays[automatic] == assays[reference])
    return rows


def judgments(starts):
    decisions = {}
    for k in base.NAMES:
        checks = Counter()
        for row in starts.values():
            off = row[k + "_off_three"]
            on = row[k + "_on_three"]
            checks["without_field"] += (
                off["tags"] != 0 and not off["changed"] and bool(row[k + "_off_pair"]["changed"])
            )
            checks["delayed"] += on["rest"] >= 50
            checks["valid"] += (
                on["rest_cleared"] + on["rest_untagged"] + on["rest_signals"] + on["rest_spikes"]
                == 0
            )
            for field in ("off", "on"):
                key = k + "_" + field + "_"
                checks["automatic"] += row[key + "automatic"]["matched"]
                p = row[key + "pair"]
                checks["pair"] += p["rest"] + p["rest_cleared"] == 0
        decisions[k] = {
            "automatic": {"matched": checks["automatic"], "passed": checks["automatic"] == 48},
            "pair": {"unchanged": checks["pair"], "passed": checks["pair"] == 48},
            "without_field": {
                "starts": checks["without_field"],
                "passed": checks["without_field"] == 24,
            },
            "delayed": {
                "starts": checks["delayed"],
                "controlled": checks["valid"],
                "passed": checks["valid"] == 24 and checks["delayed"] >= 20,
            },
        }
    return decisions


def audit(rows, x, binary=None):
    counters = Counter()
    means = {}
    starts = {}
    for n, (seed, items) in zip(SEEDS, batches(rows), strict=True):
        if seed != n:
            raise ValueError("unexpected order")
        values = group(items, n, counters, binary)
        starts[str(n)] = values
        for key, d in values.items():
            means.setdefault(key, Counter()).update(d)
    if (
        counters["blank_active"]
        or x["starts"] != starts
        or x["means"] != means
        or x["decisions"] != judgments(starts)
    ):
        raise ValueError("different results or decisions")
    return dict(counters)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--binary", type=Path, help="Also rerun all conditions on the native model")
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates), args.binary))
