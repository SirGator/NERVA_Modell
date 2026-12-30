"""Reconstruct onset relays and aligned predictions over six distinct physical locations."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

from sensory_organization.audit_alignment import Spatial
from sensory_organization.audit_foreground import archive
from sensory_organization.inputs import TEST, TRAIN
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .cohort import records

VIEWS = TRAIN + TEST
IMAGES = ("stimuli", "still")
ORDERS = ("front", "back")
ARMS = ("global", "local", "blocked", "compact", "isolated", "wide")
PLACES = ("base", "zoom", "move", "zoom2", "joint", "bold")
DELTA = (-1281, 1279, -1279, 1281)


def config(key):
    return {
        "direct": 0.7,
        "neighbor": 0.0,
        "threshold": 48,
        "rate": 0.3,
        "feedback": "subtract",
        "onset": {"minimum": 16, "both": True},
        "spread": {"strength": 0.049, "probe": 0.049, "delay": 30},
        "alignment": {"veto": 0.1, "reverse": False, "center_only": False},
        "regions": {
            "width": 8 if key in ("isolated", "wide") else 4,
            "radius": int(key not in ("compact", "isolated")),
            "minimum": 8,
            "mode": key if key in ("global", "blocked") else "local",
        },
    }


def probe(shift, mode, order, z, counts):
    settings = config(mode)
    if not same_config(z["settings"], settings):
        raise ValueError("unapproved sensory parameters")
    sim = Spatial(z, settings)
    for v, record in zip(PLACES if order == "front" else PLACES[::-1], z["exposure"], strict=True):
        sim.frame(archive("stimuli")[v, "h"]["changes"], record, True)
    sim.check_weights(z["weights"])
    out = {}
    if z["tests"][-1] != z["tests"][0]:
        raise ValueError("order-dependent test responses")
    for (source, v, c), record in zip(
        product(IMAGES, VIEWS, "imcxwghry"), z["tests"][:-2], strict=True
    ):
        inputs = [(p + shift, rgb) for p, rgb in archive(source)[v, c]["changes"]]
        sim.frame(inputs, record, False)
        still = archive("still")[v, c]
        pixels = {
            (i + shift + 1) * (1 if sum(rgb) > 0 else -1)
            for i, rgb in still["changes"]
            if abs(sum(rgb)) >= 144
        }
        field = set(record["signal"])
        electrodes = set(record["cue"]) == {i - 64 for i in still["compact"]}
        out[f"{source}-{v}-{c}"] = {
            "exact": electrodes,
            "field": field == pixels,
            "lost": len(pixels - field),
            "added": len(field - pixels),
            "passed": electrodes and field == pixels,
        }
    sim.frame([], z["tests"][-2], False)
    first = [(p + shift, rgb) for p, rgb in archive("stimuli")["base", "i"]["changes"]]
    sim.frame(first, z["tests"][-1], False)
    counts.update(sim.counts)
    return out


def audit(rows, x):
    needed = set(product(range(4), ARMS, ORDERS))
    totals = {}
    counts = Counter()
    learned = {}
    budget = {}
    for row in rows:
        meta = row["description"]
        n, name = meta["seed"], meta["name"]
        mode, order = name.split("-")
        needed.remove((n, mode, order))
        (record,) = row["records"]
        z = record["response"]
        regions = config(mode)["regions"]
        if meta["spec"] != {"regions": regions, "reverse": order == "back"}:
            raise ValueError("different order or regional scope")
        size = (z["cells"], z["contacts"], z["pixels"])
        if budget.setdefault((n, regions["width"], regions["radius"]), size) != size:
            raise ValueError("different cells or contacts")
        values = probe(DELTA[n], mode, order, z, counts)
        if values != x["moves"][str(n)][name]:
            raise ValueError("different per-letter result")
        state = {
            2 * z["pixels"][i // 2] + i % 2: w
            for i, w in enumerate(z["weights"])
            if w != float(np.float32(0.0001))
        }
        if learned.setdefault(name, state) != state:
            raise ValueError("probe selection changed trained state")
        summary = totals.setdefault(name, {k: Counter() for k in IMAGES})
        for label, sample in values.items():
            summary[label.split("-")[0]].update(sample)
    if (
        needed
        or totals != x["means"]
        or set(x["moves"]) != set("0123")
        or any(set(panel) != set(totals) for panel in x["moves"].values())
    ):
        raise ValueError("unmatched studies")
    differences = {}
    for mode in ARMS:
        a, b = [learned[mode + "-" + order] for order in ORDERS]
        differences[mode] = sum(a.get(i) != b.get(i) for i in set(a) | set(b))
    if differences != x["changed"]:
        raise ValueError("different learned contacts")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates)))
