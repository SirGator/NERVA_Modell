"""Rebuild moving rectangles, signed pixels, neural activity and the same-image endpoint."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.audit_alignment import Spatial
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_glyph_field import SYMBOLS, VIEWS
from .cohort import records
from .glyph_inputs import inputs
from .spatial import measure
from .support_replay import Supported

LAYOUTS = {
    "paired": (False, 0.10),
    "weak": (False, 0.03),
    "strict": (True, 0.10),
    "wide": (True, 0.03),
    "printed": (True, 0.03),
}
MODES = ("still", "move", "far", "dark", "near", "edge", "nine")
WIDE = {
    "center": 0.925,
    "lateral": 0.01,
    "restore": True,
    "learn": False,
    "span": {"inner": 1, "outer": 4, "radius": 4},
}


def moving(template):
    contrast = {p: rgb[0] for p, rgb in template}
    for y, x in product(range(264, 284), range(381, 397)):
        p = y * 1280 + x
        contrast[p] = contrast.get(p, 0) - 255
        contrast[p + 16] = 255
    return [(i, [amount] * 3) for i, amount in contrast.items() if amount]


def additions(condition):
    if condition in ("move", "still"):
        return []
    p = 344699 if condition in ("near", "edge") else 20496
    sign = -1 if condition in ("dark", "edge") else 1
    count = 9 if condition == "nine" else 8
    return [sign * (p + step + 1) for step in (0, 1, 2, 1280, 1281, 1282, 2560, 2561, 2562)[:count]]


def simulate(z, v, name, totals):
    supported, strength = LAYOUTS[name]
    cfg = z["settings"]
    if cfg["spatial"] != "paired" or abs(cfg["alignment"]["veto"] - strength) > 1e-7:
        raise ValueError("unapproved measurement or veto")
    if supported:
        if not same_config(WIDE, cfg["support"]):
            raise ValueError("unapproved tissue")
        sim = Supported(z, cfg)
        frame = sim.frame
    else:
        if "support" in cfg:
            raise ValueError("no local support expected")
        sim = Spatial(z, cfg)

        def frame(img, trace, training=False):
            sim.frame(img, trace, training, electrodes=lambda p, w: measure(p, "paired", w))

    data = inputs()[v]
    (exposure,) = z["exposure"]
    frame(moving(data["f"] if name == "printed" else []), exposure, True)
    sim.check_weights(z if supported else z["weights"])
    out = {k: {} for k in SYMBOLS}
    for (mode, k), trace in zip(product(MODES, SYMBOLS), z["tests"][:-2], strict=True):
        changes = data[k]
        d = additions(mode)
        trial = changes if mode == "still" else [(p - 1279, rgb) for p, rgb in moving(changes)]
        trial = trial + [(abs(p) - 1, [255 if p > 0 else -255] * 3) for p in d]
        frame(trial, trace)
        shape = [p + 1 for p, rgb in changes if rgb[0] >= 48]
        ideal = measure(shape, "paired")
        target = shape if mode == "still" else [p - 1279 for p in shape]
        passed = trace["supported" if supported else "signal"]
        out[k][mode] = {
            "exact": trace["cue"] == ideal,
            "shared": sum(i in ideal for i in trace["cue"]),
            "field": target == passed,
            "aligned": sorted(target + d) == sorted(trace["signal"]),
            "lost": sum(p not in passed for p in target),
            "added": sum(p not in target for p in passed),
        }
    frame([], z["tests"][-2])
    frame(data["a"], z["tests"][-1])
    totals.update(sim.counts)
    return out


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
        raise ValueError("missing trial")
    for key in LAYOUTS:
        results = [x["views"][v][key][k] for v, k in product(VIEWS, SYMBOLS)]
        for mode in MODES:
            total = Counter()
            for item in results:
                total.update(item[mode])
            if dict(total) != x["means"][key][mode]:
                raise ValueError("different number of failures")
        for score in ("exact", "field"):
            common = sum(t["still"][score] and t["far"][score] for t in results)
            if common != x["both"][key][score]:
                raise ValueError("different same-image endpoint")
    if (x["both"]["wide"]["exact"] >= 92) != x["passed"]:
        raise ValueError("different threshold")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
