"""Independently verify the extra probes and paired changes against the native baseline."""

import json
import subprocess
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.trials import digest, encode, read

from . import audit_visual_placement as base
from .cohort import records

PARENT = Path(__file__).parent / "results/visual-placement.jsonl.xz"
ROUTES = {
    "frozen": ("frozen", "reference"),
    "retained": ("learned", "reference"),
    "reset": ("learned", "reset_all"),
}


def profiles(panel, graph, name):
    entries = panel["report"]["contacts"]
    old_states = {}
    params = {}
    for i, cfg, (old, new) in entries:
        edge, source, target, _, inhibitory, _ = graph["edges"][i]
        u, b, rest, facilitate = map(base.decode, cfg)
        r, used, t = old
        if (
            i != edge
            or i in params
            or inhibitory
            or not 768 <= source < 1024
            or not 768 <= target < 1024
            or not 0.04999 <= u <= 0.22001
            or not 0.02699 <= b <= 0.18001
            or abs(u + b / 0.9 - 0.25) > 1e-6
            or (rest, facilitate) != (200000.0, 500000.0)
            or new[1:] != [cfg[0], None]
            or base.decode(new[0]) != 1
            or not 0 <= base.decode(r) <= 1
            or not u <= base.decode(used) <= 1
            or (t is None and old != new)
            or (t is not None and not 1 <= t <= 2500000)
        ):
            raise ValueError("wrong release class, pool or state")
        params[i] = cfg
        old_states[i] = old
    if (
        bool(params) != (name == "hippocampal")
        or sum(row[-1] is not None for row in old_states.values()) != panel["report"]["changed"]
    ):
        raise ValueError("unmatched release counts")
    return params, old_states


def masks(first, second, metric):
    return {i for i, (l, r) in enumerate(zip(first, second, strict=True)) if l[metric] != r[metric]}


def replay(entry, parent, seed, name, totals, binary=None):
    info = entry["description"]
    rec = entry["records"]
    ref = parent["records"]
    prior = ref["response"]
    job = base.job(seed, name)
    task = job | {"reset_release": True}
    panels = rec["panels"]
    if (
        rec["request"] != digest(task)
        or ref["request"] != digest(job)
        or rec["parent"] != digest(prior)
        or info["seed"] != seed
        or info["name"] != name
        or info["spec"]
        != {k: task[k] for k in ("architecture", "rule", "neuromodulation", "reset_release")}
        or set(panels) != set(ROUTES)
        or prior["seed"] != seed
        or prior["architecture"] != name.capitalize()
    ):
        raise ValueError("unmatched model, parent archive or input")
    if binary is not None:
        measured = json.loads(subprocess.check_output([binary], input=encode(task)))
        for k, (history, plan) in ROUTES.items():
            if measured[history]["fresh"][plan] != panels[k]:
                raise ValueError("new run differs")
        for history in ("frozen", "learned"):
            measured[history].pop("fresh")
        if measured != prior:
            raise ValueError("new run differs from original")
        totals["identical_replays"] += 1
    base.validate_graph(prior["graph"])
    _, inputs = base.sensor_trains(job)
    params = {}
    states = {}
    rows = {}
    for k, (history, plan) in ROUTES.items():
        new = panels[k]
        old = prior[history]["plans"][plan]
        params[k], states[k] = profiles(new, prior["graph"], name)
        if (
            new["weights"] != old["weights"]
            or new["rest"] != [[0, 0]] * 98
            or (k != "retained" and new["weights"] != prior["initial"])
        ):
            raise ValueError("unmatched weights or rest")
        for ms, key in base.TIMES.items():
            if not params[k] and old[key] != new[key]:
                raise ValueError("different response on sham")
            rows[k, ms, 0] = base.panel(old[key], inputs, ms, Counter())
            rows[k, ms, 1] = base.panel(new[key], inputs, ms, totals)
    if not (
        params["frozen"] == params["retained"] == params["reset"]
        and states["reset"] == states["retained"]
    ):
        raise ValueError("different profiles across observations")
    totals["networks"] += 1
    ids = states["frozen"]
    out = {
        "contacts": {
            "profiles": len(ids),
            "different": sum(ids[i] != states["retained"][i] for i in ids),
            "learned": sum(v[-1] is not None for v in states["retained"].values()),
            "frozen": sum(v[-1] is not None for v in ids.values()),
        }
    }
    for ms in base.TIMES:
        left = rows["frozen", ms, 0]
        right = rows["frozen", ms, 1]
        for k in ROUTES:
            original, changed = (rows[k, ms, j] for j in (0, 1))
            out[f"single_{k}_{ms}"] = base.differences(original, changed)
            if k == "frozen":
                continue
            out[f"prior_{k}_{ms}"] = base.differences(original, left)
            out[f"fresh_{k}_{ms}"] = base.differences(changed, right)
            delta = {}
            for metric in ("motor", "core", "keys"):
                a = masks(original, left, metric)
                b = masks(changed, right, metric)
                delta[metric + "_removed"] = len(a - b)
                delta[metric + "_remaining"] = len(a & b)
                delta[metric + "_added"] = len(b - a)
            out[f"paired_{k}_{ms}"] = delta
    return out


def audit(rows, x, binary=None):
    counts = Counter()
    means = {}
    starts = {}
    expected = ((seed, name) for seed in base.SEEDS for name in base.NAMES)
    for (n, k), row, previous in zip(expected, rows, records(PARENT), strict=True):
        result = replay(row, previous, n, k, counts, binary)
        starts.setdefault(str(n), {})[k] = result
        for field, items in result.items():
            means.setdefault(k, {}).setdefault(field, Counter()).update(items)

    def data(group):
        return group["hippocampal"]["paired_reset_100"]

    metrics = data(means)
    wins = sum(data(item)["core_removed"] > data(item)["core_added"] for item in starts.values())
    before = metrics["core_remaining"] + metrics["core_removed"]
    after = metrics["core_remaining"] + metrics["core_added"]
    decision = {
        "before": before,
        "after": after,
        "wins": wins,
        "passed": after <= 109 and wins >= 16,
    }
    if (
        before != 219
        or counts["blank_active"]
        or x["starts"] != starts
        or x["means"] != means
        or x["decision"] != decision
    ):
        raise ValueError("incorrect responses or decision")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--binary", type=Path, help="Also rerun the model and compare every observation")
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates), args.binary))
