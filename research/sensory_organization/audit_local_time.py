"""Independently count switches, infer local delays from recorded spikes and check controls."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import median

import numpy as np

from .audit_confirmation import recount
from .trials import read


def infer(block):
    times = defaultdict(dict)
    if len(block["traces"]) != 48 or len(block["initial"]) != 480:
        raise ValueError("incomplete anatomy or calibration")
    for n, events in enumerate(block["traces"]):
        for i, t in events:
            if n in times[i]:
                raise ValueError("multiple times for the same cell")
            times[i][n] = t
    edges = {}
    local = {"onset": set(), "pair": set()}
    for target in range(240, 480):
        for ix, src in enumerate(block["initial"][target][:6]):
            place = target * 12 + ix
            edges[place] = (target, src % 5 == 4)
            x, y = times[src], times[target]
            if x and y:
                if 360 <= median(y.values()) - median(x.values()) <= 960:
                    local["onset"].add(place)
                if any(360 <= y[n] - x[n] <= 960 for n in x.keys() & y.keys()):
                    local["pair"].add(place)
    if len(edges) != 1440:
        raise ValueError("wrong number of local contacts")
    return edges, local


def inspect(archive, summary, pilot=False):
    seeds = range(29900, 29906) if pilot else range(29920, 29960)
    arms = "free onset onsetcontrol pair paircontrol oracle all"
    if pilot:
        arms += " early earlycontrol shift both back"
    arms = arms.split()
    modes = ("interleaved", "inverted")
    rows = []
    checked = 0
    for seed, block in zip(seeds, archive, strict=True):
        if block["seed"] != seed:
            raise ValueError("invalid cohort")
        lookup = {row["description"]["name"]: row for row in block["trials"]}
        rows.extend(block["trials"])
        for t in modes:
            edges, local = infer(block["calibration"][t])
            for rule, order in product(local, ("ab", "ba")):
                direct = lookup[f"{t}-{rule}-{order}"]
                control = lookup[f"{t}-{rule}control-{order}"]["description"]["spec"]
                selected = sorted(local[rule])
                for record in direct["records"]:
                    actual = (
                        direct["description"]["spec"]["intervention"]["contacts"]
                        if pilot
                        else record["response"]["calibrated"]
                    )
                    if actual != selected:
                        raise ValueError("independently inferred contacts differ")
                    checked += 1
                ids = control["intervention"]["contacts"]
                if len(ids) != len(set(ids)) or Counter(edges[p] for p in ids) != Counter(
                    edges[p] for p in selected
                ):
                    raise ValueError("mismatched random intervention")
    stats = recount(
        rows, {(f"{t}-{a}", o, s) for t, a, o, s in product(modes, arms, ("ab", "ba"), seeds)}
    )
    values = defaultdict(list)
    for a, s in product(arms, seeds):
        sums = sum((stats[f"{t}-{a}", s] for t in modes), Counter())
        result = summary["starts"][str(s)][a]
        for k in ("both", "known", "acquire", "kept", "old", "new", "tie", "silent", "accuracy"):
            n = 96 if k in ("both", "known") else 192 if k in ("accuracy", "silent", "tie") else 48
            v = sums[k] / n
            if abs(result[k] - v) > 1e-10:
                raise ValueError((s, a, k))
            if k == "both":
                values[a].append(v)
    if not pilot:
        sample = np.random.default_rng(20261230).integers(len(seeds), size=(99999, len(seeds)))
        for key, arm in (("random", "onsetcontrol"), ("all", "all")):
            diff = np.subtract(values["onset"], values[arm])
            exact = np.quantile(diff[sample].mean(axis=1), [0.0125, 0.9875])
            recorded = summary["primary"][key]
            if abs(recorded["mean"] - diff.mean()) > 1e-10 or not np.allclose(
                exact, recorded["interval"], rtol=0, atol=1e-10
            ):
                raise ValueError("different primary interval")
    return {"runs": len(rows) * 4, "inferred_masks": checked, "scores": 9 * len(seeds) * len(arms)}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--pilot", action="store_true")
    args = p.parse_args()
    print(inspect(read(args.archive), read(args.estimates), args.pilot))
