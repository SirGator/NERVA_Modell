"""Reconstruct local guard spikes and verify clipping both inside and outside learned motion."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_field_transfer import WIDE, additions, moving
from .audit_glyph_field import SYMBOLS, VIEWS
from .cohort import records
from .glyph_inputs import inputs
from .spatial import measure
from .support_replay import Supported

LAYOUTS = {
    "off": ("disconnected", 0.015),
    "global": ("global", 0.015),
    "same": ("same", 0.015),
    "matched": ("opposite", 0.015),
    "strict": ("opposite", 0.03),
    "weak": ("opposite", 0.01),
    "loose": ("opposite", 0.005),
}
BLOCKS = {"sixteen": 16, "seventeen": 17, "twentyfour": 24, "twentysix": 26}
MODES = ("still", "move", "far", "near", "edge", "nine", *BLOCKS, "margin", "outside")


def render(data, mode):
    offset = {"margin": -4, "outside": -36}.get(mode, 0)
    target = [p + 1 for p, c in data if c[0] >= 48]
    if mode == "still":
        return data, target, [], target
    if mode in BLOCKS:
        extra = [20497 + row * 1280 + col for row, col in product(range(6), range(5))][
            : BLOCKS[mode]
        ]
    elif offset:
        extra = []
    else:
        extra = additions(mode)
    values = Counter({i - 1279: c[0] for i, c in moving([])})
    values.update({i - 1279 + offset: c[0] for i, c in data})
    values.update({abs(p) - 1: 255 if p > 0 else -255 for p in extra})
    image = [(i, [c] * 3) for i, c in values.items() if c]
    return image, [p - 1279 + offset for p in target], extra, target


def simulate(z, v, name, counts):
    focus, veto = LAYOUTS[name]
    cfg = z["settings"]
    if (
        cfg["spatial"] != "paired"
        or not same_config(WIDE | {"focus": focus}, cfg["support"])
        or not same_config({"veto": veto, "reverse": False, "center_only": False}, cfg["alignment"])
    ):
        raise ValueError("unexpected projection")
    model = Supported(z, cfg)
    (training,) = z["exposure"]
    model.frame(moving([]), training, True)
    model.check_weights(z)
    data = inputs()[v]
    scores = {i: {} for i in SYMBOLS}
    for (m, k), t in zip(product(MODES, SYMBOLS), z["tests"][:-2], strict=True):
        image, target, extra, original = render(data[k], m)
        model.frame(image, t)
        if m == "move" and model.previous.conflict:
            counts[name + "_conflicts"] += 1
        if m == "margin" and sorted(t["signal"]) == sorted(target):
            counts[name + "_aligned_losses"] += len(set(target) - set(t["supported"]))
        signals = t["supported"]
        scores[k][m] = {
            "aligned": sorted(t["signal"]) == sorted(target + extra),
            "field": signals == target,
            "exact": t["cue"] == measure(original, "paired"),
            "added": sum(s not in target for s in signals),
            "lost": sum(s not in signals for s in target),
            "silent": t["cue"] == [],
        }
    model.frame([], z["tests"][-2])
    model.frame(data["a"], z["tests"][-1])
    counts.update(model.counts)
    return scores


def audit(rows, x):
    seen = set(product(LAYOUTS, VIEWS))
    counts = Counter()
    for row in rows:
        meta = row["description"]
        v, k = VIEWS[meta["seed"]], meta["name"]
        seen.remove((k, v))
        if simulate(row["records"][0]["response"], v, k, counts) != x["views"][v][k]:
            raise ValueError("different comparison")
    if seen:
        raise ValueError("incomplete evidence")
    for k, m in product(LAYOUTS, MODES):
        totals = Counter()
        for v, s in product(VIEWS, SYMBOLS):
            totals.update(x["views"][v][k][s][m])
        if dict(totals) != x["means"][k][m]:
            raise ValueError("different summary")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
