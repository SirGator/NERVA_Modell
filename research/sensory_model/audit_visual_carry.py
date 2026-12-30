"""Independently reconstruct both visual curricula, their wiring and the paired decisions."""

from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from sensory_organization.inputs import HASHES
from sensory_organization.trials import read

from . import audit_visual_hemispheres as verify
from .cohort import batches, records

REVISION = "7aff6d19920b03f7cd4347f2cbb1ed094f410a62"
SEEDS = range(31900, 31924)
GROUPS = tuple(product(("cortical", "hippocampal"), ("native", "h4_clusters")))
MODES = (("direct", "Three"), ("carry", "ThreeAccumulated"))


def assignment(seed, profile, graph, rule):
    return verify.job(seed, profile, verify.LAYOUTS[graph]) | {
        "rule": rule,
        "neuromodulation": True,
    }


def differences(x, y):
    if any(x[k] != y[k] for k in ("initial", "graph", "config", "sensor")):
        raise ValueError("unmatched models")
    a, b = x["interference"], y["interference"]
    counts = Counter()
    for order in ["ab", "ba"]:
        if a[order]["none"] != b[order]["none"]:
            raise ValueError("different frozen reference")
        ledgers = [m[order]["both"] for m in (a, b)]
        weights = [m["weights"] for m in ledgers]
        for mode, item in zip(("direct", "carry"), ledgers, strict=True):
            counts[mode + "_updates"] += sum(
                sum(row[-1] for row in block) for block in item["history"]
            )
            counts[mode + "_changed"] += sum(
                w != x["initial"][i] for i, w in enumerate(item["weights"])
            )
        counts["weights"] += sum(len(set(pair)) == 2 for pair in zip(*weights, strict=True))
        for p, q in zip(*(m["trials"][:12] for m in ledgers), strict=True):
            for field in ("motor", "core"):
                counts[field] += sorted(p[field]) != sorted(q[field])
                counts[field + "_counts"] += sorted(c for c, _ in p[field]) != sorted(
                    c for c, _ in q[field]
                )
            counts["keys"] += sorted(p["keys"]) != sorted(q["keys"])
    return counts


def learning_control(model):
    """Descriptive check for a silent readout or equal responses without any training."""
    counts = Counter()
    for order in ("ab", "ba"):
        data = model["interference"][order]
        for learned, frozen in zip(
            data["both"]["trials"][:12], data["none"]["trials"][:12], strict=True
        ):
            counts["probes"] += 1
            counts["active_choices"] += bool(learned["keys"])
            for key in ("core", "motor", "keys"):
                counts[key + "_vs_frozen"] += sorted(learned[key]) != sorted(frozen[key])
    return counts


def judgments(starts):
    out = {}
    for profile, graph in GROUPS:
        key = profile + "_" + graph
        paired = [v[key] for v in starts.values()]
        first = []
        protection = Counter()
        for row in paired:
            x, y = row["direct"], row["carry"]
            first.append(y["first_core"]["exact"] - x["first_core"]["exact"])
            protection["acquired"] += y["first_core"]["changed"] - x["first_core"]["changed"]
            protection["second"] += y["second_core"]["exact"] - x["second_core"]["exact"]
        successes = sum(v >= 1 for v in first)
        out[key] = {
            "first_gains": first,
            "gain": sum(first),
            "wins": successes,
            **protection,
            "preservation": successes >= 12 and sum(first) >= 15 and min(protection.values()) >= -8,
        }
        for f in ("core", "keys", "motor"):
            keep = [row["difference"][f] for row in paired if row["difference"][f]]
            out[key][f] = {"starts": len(keep), "frequent": len(keep) >= 12}
    return out


def single(seed, group, binary=None):
    counts = Counter()
    values = {}
    rows = iter(group)
    engine = None
    native = {}
    for profile, graph in GROUPS:
        label = profile + "_" + graph
        observed = []
        result = {}
        for mode, rule in MODES:
            row = next(rows, None)
            if row is None:
                raise ValueError("missing model")
            task = assignment(seed, profile, graph, rule)
            if engine is None:
                engine = row["description"]["engine"]
                if len(engine) != 64 or any(c not in "0123456789abcdef" for c in engine):
                    raise ValueError("invalid native fingerprint")
            if row["description"] != {
                "seed": seed,
                "name": label + "_" + mode,
                "revision": REVISION,
                "inputs": HASHES,
                "engine": engine,
                "spec": {
                    k: task[k] for k in ("architecture", "interference", "neuromodulation", "rule")
                },
            }:
                raise ValueError("different paired treatment or engine")
            z = row["records"]["response"]
            observed.append(z)
            initial = native.setdefault(profile, z)
            result[mode] = verify.verify(row, task, verify.LAYOUTS[graph], initial, counts, binary)
            for metric, value in learning_control(z).items():
                counts[mode + "_" + metric] += value
        result["difference"] = differences(*observed)
        values[label] = result
    if next(rows, None) is not None:
        raise ValueError("extra model")
    return seed, engine, counts, values


def audit(rows, estimates, binary=None, jobs=1):
    starts = {}
    totals = Counter()
    engines = set()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = pool.map(lambda batch: single(*batch, binary), batches(rows))
        for n, (seed, engine, counts, values) in zip(SEEDS, results, strict=True):
            if seed != n or values != estimates["starts"][str(n)]:
                raise ValueError(f"mismatched estimate for {n}")
            starts[str(n)] = values
            engines.add(engine)
            totals.update(counts)
    if len(engines) != 1 or starts != estimates["starts"]:
        raise ValueError("different engine or seeds")
    expected = {}
    for p, g in GROUPS:
        label = p + "_" + g
        values = [row[label] for row in starts.values()]
        summary = {}
        for mode in ("direct", "carry"):
            summary[mode] = {field: Counter() for field in values[0][mode]}
            for row in values:
                for k, v in row[mode].items():
                    summary[mode][k].update(v)
        summary["difference"] = Counter()
        for row in values:
            summary["difference"].update(row["difference"])
        expected[label] = summary
    if expected != estimates["means"] or judgments(starts) != estimates["decisions"]:
        raise ValueError("totals or paired decision differ")
    return dict(totals)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("estimates", type=Path)
    parser.add_argument("--binary", type=Path, help="Also rerun all native models")
    parser.add_argument("--jobs", type=int, choices=range(1, 17), default=1)
    args = parser.parse_args()
    print(audit(records(args.archive), read(args.estimates), args.binary, args.jobs))
