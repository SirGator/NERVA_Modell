"""Reconstruct every directed target, exposure, learning mask and preserved response."""

import json
import random
import subprocess
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.trials import digest, encode, read

from . import audit_visual_placement as base
from .cohort import batches, records

SEEDS = range(31720, 31744)
LAYOUTS = {
    "native": None,
    "h1": ([256], 0, "Mixed"),
    "h2": ([128, 128], 1, "Mixed"),
    "h3": ([86, 85, 85], 1, "Mixed"),
    "h4": ([64] * 4, 1, "Mixed"),
    "h6": ([43] * 4 + [42, 42], 1, "Mixed"),
    "h8": ([32] * 8, 1, "Mixed"),
    "h16": ([16] * 16, 1, "Mixed"),
    "h4_closed": ([64] * 4, 0, "Mixed"),
    "h4_half": ([64] * 4, 2, "Mixed"),
    "h4_layers": ([64] * 4, 1, {"Layers": 4}),
    "h4_clusters": ([64] * 4, 1, {"Clusters": 4}),
    "h2_small": ([64, 192], 1, "Mixed"),
    "h2_large": ([192, 64], 1, "Mixed"),
}
INDICES = [24, 25, 26, 27, 32, 33, 34, 35, 40, 41, 42, 43, 48]


def job(seed, k, layout):
    exposure = base.job(seed, k)
    exposure["lessons"] = []
    for j, items in enumerate(([0, 1, 8, 9, 16, 17], [2, 3, 10, 11, 18, 19])):
        rng = random.Random("hemispheres/" + str(seed) + "/" + str(j))
        for _ in range(4):
            exposure["lessons"].extend(rng.sample(items, 6))
        exposure["lessons"] += [48, 48]
    exposure["interference"] = {
        "probes": INDICES,
        "layout": None
        if layout is None
        else dict(zip(("sizes", "bridges", "tissue"), layout, strict=True)),
    }
    return exposure


def draws(seed):
    mask = (1 << 64) - 1
    while True:
        seed = (seed + 0x9E3779B97F4A7C15) & mask
        x = ((seed ^ (seed >> 30)) * 0xBF58476D1CE4E5B9) & mask
        x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & mask
        yield x ^ (x >> 31)


def shuffled(seq, g):
    v = list(seq)
    for count in range(len(v), 1, -1):
        chosen = next(g) % count
        v[count - 1], v[chosen] = v[chosen], v[count - 1]
    return v


def expected(seed, layout):
    ids = range(768, 1024)
    if layout is None:
        return [list(ids)], None
    sizes, bridges, tissue = layout
    ordered = iter(shuffled(ids, draws(seed ^ 0x972D4233C5B6B11E)))
    parts = [[next(ordered) for _ in range(count)] for count in sizes]
    graph = {}
    for i, here in enumerate(parts):
        following = parts[(i + 1) % len(parts)]
        length = len(here)
        block = length if tissue == "Mixed" else length // 4
        rng = draws(seed ^ 0xC92253ED80454FCB ^ i)
        links = shuffled(range(len(following)), rng)
        internal = shuffled(range(1, block), rng)
        other = shuffled(range(block), rng)
        for pos, src in enumerate(here):
            section, r = divmod(pos, block)
            to_next = ((section + 1) * block) % length
            if tissue == {"Layers": 4}:
                dest = [here[to_next + (r + v) % block] for v in other[: 4 - bridges]]
            else:
                size = 4 - bridges - int(tissue == {"Clusters": 4})
                dest = [here[section * block + (r + v) % block] for v in internal[:size]]
                if size < 4 - bridges:
                    dest.append(here[to_next + (r + other[0]) % block])
            graph[src] = dest + [following[(pos + v) % len(following)] for v in links[:bridges]]
    return parts, graph


def validate(z, layout, native):
    parts, rows = expected(z["seed"], layout)
    base.validate_graph(z["graph"])
    if (
        z["initial"] != native["initial"]
        or z["config"] != native["config"]
        or z["interference"]["parts"] != parts
        or z["sensor"] != native["sensor"]
    ):
        raise ValueError("unmatched initial graph, configuration or partition")
    rank = {j: i for i, g in enumerate(parts) for j in g}
    observed = {i: [] for i in rank}
    trial = {"local": set(), "bridge": set()}
    for e, ref in zip(z["graph"]["edges"], native["graph"]["edges"], strict=True):
        i, src, target, delay, negative, enabled = e
        if ref[1] in rank and ref[2] in rank:
            observed[src].append(target)
            trial["local" if rank[src] == rank[target] else "bridge"].add(i)
            if ref != [i, src, ref[2], delay, negative, enabled]:
                raise ValueError("non-target change in a recurrent contact")
        elif ref != e:
            raise ValueError("different sensory or motor contact")
    if (
        any(len(v) != 4 or len(set(v)) != 4 or j in v for j, v in observed.items())
        or rows is not None
        and observed != rows
    ):
        raise ValueError("wrong contact target or degree")
    return trial


def classify(a, b, c, d):
    changed = int(b != a)
    eligible = int(changed and b != c)
    exact = int(eligible and b == d)
    other = int(eligible and c == d)
    left = set(a)
    mine = set(b)
    right = set(c)
    both = set(d)
    events = left.symmetric_difference(mine)
    same = sum((s in both) == (s in mine) and (s in right) == (s in left) for s in events)
    return {
        "changed": changed,
        "eligible": eligible,
        "exact": exact,
        "other": other,
        "mixed": eligible - exact - other,
        "effect": int(c != d),
        "events": len(events),
        "repeat": same,
    }


def verify(row, task, layout, native, counts, binary=None):
    data = row["records"]
    z = data["response"]
    a = z["interference"]
    cfg = z["config"]
    if (
        data["request"] != digest(task)
        or z["seed"] != task["seed"]
        or cfg["seed"] != task["seed"]
        or z["architecture"] != task["architecture"]
        or cfg["architecture"] != task["architecture"]
        or z["rule"] != task["rule"]
        or cfg["neuromodulation"] != task["neuromodulation"]
        or cfg["kind"] != "Recurrent"
        or cfg["keyboard"] != "Full"
        or not cfg["learning"]
        or any(cfg[k] for k in ("feedback", "development", "homeostasis"))
        or a["layout"] != task["interference"]["layout"]
        or z["sensor"]
        != {"mode": "Rgb", "resolution": 16, "coding": "Deterministic", "max_rate_hz": 120.0}
    ):
        raise ValueError("different model, schedule or input")
    if binary is not None:
        if json.loads(subprocess.check_output([binary], input=encode(task))) != z:
            raise ValueError("different native interference replay")
        counts["identical_replays"] += 1
    groups = validate(z, layout, native)
    contacts = Counter({k: len(v) for k, v in groups.items()})
    out = {"contacts": contacts}
    for order in ("ab", "ba"):
        d = a[order]
        if set(d) != {"none", "first", "second", "both"} or any(
            list(map(len, item["history"])) != [26, 26] for item in d.values()
        ):
            raise ValueError("missing or extra block")
        if (
            d["none"]["weights"] != z["initial"]
            or d["first"]["history"][0] != d["both"]["history"][0]
            or d["none"]["history"][0] != d["second"]["history"][0]
        ):
            raise ValueError("wrong starting history")
        lessons = task["lessons"]
        rates, queries = base.sensor_trains(
            task | {"lessons": lessons if order == "ab" else lessons[26:] + lessons[:26]}
        )
        inputs = [queries[i] for i in INDICES]
        panels = {}
        for arm in ("none", "first", "second", "both"):
            group = d[arm]
            if len(group["weights"]) != 4936 or any(
                not 0 <= base.decode(v) <= 2 for v in group["weights"]
            ):
                raise ValueError("missing or illegal contact")
            for j, (block, regime) in enumerate(
                zip(group["history"], ("first", "second"), strict=True)
            ):
                if (
                    any(len(v) != 4 or any(type(n) is not int or n < 0 for n in v) for v in block)
                    or [v[0] for v in block] != rates[26 * j : 26 * (j + 1)]
                    or (arm not in (regime, "both") and sum(v[3] for v in block) != 0)
                ):
                    raise ValueError("wrong sensor activity or learning phase")
            v = base.panel(group["trials"], inputs, 5100, counts)
            if len(v) != 13 or any(v[-1].values()):
                raise ValueError("control image not silent")
            panels[arm] = v[:-1]
            counts["histories"] += 1
        for key, ids in groups.items():
            contacts[key + "_changed"] += sum(
                z["initial"][i] != d["both"]["weights"][i] for i in ids
            )
        for i in range(12):
            phase = "first" if ((i % 4) // 2) == int(order == "ba") else "second"
            other = "first" if phase == "second" else "second"
            for metric in ("motor", "keys", "core"):
                values = [panels[k][i][metric] for k in ["none", phase, other, "both"]]
                out.setdefault(phase + "_" + metric, Counter()).update(classify(*values))
    counts["models"] += 1
    counts["contacts"] += len(z["graph"]["edges"])
    return out


def decisions(starts):
    out = {}
    for p, (candidate, base_name) in product(base.NAMES, (("h4", "h1"), ("h4_clusters", "h4"))):
        key = p + "_" + candidate
        ref = p + "_" + base_name
        diff = []
        changed = other = 0
        for item in starts.values():
            a, b = item[key], item[ref]
            diff.append(a["first_core"]["exact"] - b["first_core"]["exact"])
            changed += a["first_core"]["changed"] - b["first_core"]["changed"]
            other += a["second_core"]["exact"] - b["second_core"]["exact"]
        better = sum(v >= 1 for v in diff)
        out[key] = {
            "reference": base_name,
            "gains": diff,
            "total": sum(diff),
            "wins": better,
            "first_changed": changed,
            "second_exact": other,
            "passed": sum(diff) >= 15 and better >= 12 and changed >= -8 and other >= -8,
        }
    return out


def audit(rows, x, binary=None):
    totals = Counter()
    starts = {}
    means = {}
    for seed, (n, group) in zip(SEEDS, batches(rows), strict=True):
        if seed != n:
            raise ValueError("wrong seed")
        references = {}
        starts[str(n)] = values = {}
        for row, (profile, label) in zip(group, product(base.NAMES, LAYOUTS), strict=True):
            name = profile + "_" + label
            spec = LAYOUTS[label]
            task = job(seed, profile, spec)
            if row["description"]["name"] != name or row["description"]["spec"] != {
                k: task[k] for k in ("rule", "architecture", "neuromodulation", "interference")
            }:
                raise ValueError("different study variant")
            native = references.setdefault(profile, row["records"]["response"])
            result = verify(row, task, spec, native, totals, binary)
            values[name] = result
            for k, fields in result.items():
                means.setdefault(name, {}).setdefault(k, Counter()).update(fields)
    if x["means"] != means or x["starts"] != starts or x["decisions"] != decisions(starts):
        raise ValueError("different retention result")
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--binary", type=Path, help="Also rerun all native models")
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates), args.binary))
