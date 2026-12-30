"""Independently place every patch, replay both signs and verify the four sides separately."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.audit_foreground import archive, compact
from sensory_organization.inputs import TEST, TRAIN
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_field_transfer import WIDE, moving
from .audit_glyph_field import SYMBOLS, VIEWS
from .cohort import records
from .glyph_inputs import inputs
from .spatial import measure
from .support_replay import Supported

VIEWS_ALL = [("desktop", v) for v in TRAIN + TEST] + [("raster", v) for v in VIEWS]
ARMS = ("selected", "lower", "always", "center", "disconnected")
TAGS = (
    "still",
    "move",
    "movenear",
    "near",
    "left",
    "top",
    "right",
    "bottom",
    "dim",
    "strip",
    "line",
    "sixteen",
)


def stimuli(source, view):
    if source == "desktop":
        symbols = "imcxhrywg"
        page = {k: archive("still")[view, k]["changes"] for k in symbols}
        maps = {k: archive("stimuli")[view, k]["changes"] for k in symbols}
        example = maps["h"]
    else:
        page = {k: inputs()[view][k] for k in sorted(SYMBOLS)}
        maps = {k: moving(draw) for k, draw in page.items()}
        example = moving([])
    return page, maps, example


def patches(example):
    corners = [divmod(p, 1280) for p, rgb in example if min(rgb) < 0]
    y, x = zip(*corners, strict=True)
    lo, hi = min(x) + 1, max(x) + 1
    up, down = min(y) - 1, max(y) - 1
    mx, my = (lo + hi) // 2, (up + down) // 2

    def draw(cx, cy, holes, level=206):
        return [
            (cx + a + (cy + b) * 1280, [level] * 3)
            for b, a in product((-1, 0, 1), repeat=2)
            if (a, b) not in holes
        ]

    def block(z, col, row, width, n):
        return [(col + i % width + 1280 * (row + i // width), [z] * 3) for i in range(n)]

    near = block(255, lo - 3, up + 6, 3, 8)
    return {
        "still": [],
        "move": [],
        "movenear": near,
        "near": near,
        "left": draw(lo - 2, my, {(-1, -1)}),
        "top": draw(mx, up - 2, {(1, -1)}),
        "right": draw(hi + 2, my, {(1, 1)}),
        "bottom": draw(mx, down + 2, {(-1, 1)}),
        "dim": block(179, lo - 3, up + 6, 3, 8),
        "strip": block(255, lo - 2, up + 6, 2, 8),
        "line": block(255, lo - 1, up + 6, 1, 8),
        "sixteen": block(255, 16, 16, 5, 16),
        "square": draw(17, 17, set(), 255),
    }


def score(raw, test, shift):
    on = [p + 1 for p, rgb in raw if sum(rgb) >= 144]
    expected = sorted(i + shift for i in on)
    electrodes = measure(on, "paired") + [128 + j for j in compact(on, 1280)]
    actual = test["supported"]
    field = actual == expected
    cue = electrodes == test["cue"]
    return {
        "field": field,
        "exact": cue,
        "passed": field and cue,
        "added": sum(q not in expected for q in actual),
        "lost": sum(q not in actual for q in expected),
    }


def view_scores(source, view, name, z, counts):
    s = z["settings"]
    expected = {
        "level": 180,
        "minimum": 6 if name == "lower" else 7,
        "surround": 0.0 if name == "center" else 1.0,
        "motion": name != "always",
        "veto": 0.0 if name == "disconnected" else 1.2,
    }
    if not (
        same_config(s["support"], WIDE | {"focus": "opposite", "contrast": expected})
        and s["secondary_local"]
        and s["spatial"] == "paired"
        and same_config(s["alignment"], {"veto": 0.015, "reverse": False, "center_only": False})
    ):
        raise ValueError("unapproved contrast study")
    page, maps, example = stimuli(source, view)
    model = Supported(z, s)
    (exposure,) = z["exposure"]
    model.frame(example, exposure, True)
    model.check_weights(z)
    noise = patches(example)
    results = {}
    for (mode, k), test in zip(product(TAGS, page), z["tests"][:-3], strict=True):
        delta = 0 if mode == "still" else 1 - 1280
        data = maps[k] if mode.startswith("move") else page[k]
        image = [(p + delta, rgb) for p, rgb in data] + noise[mode]
        if len(dict(image)) != len(image):
            raise ValueError("obscured target")
        model.frame(image, test)
        results[mode + "-" + k] = score(page[k], test, delta)
    square, blank, copy = z["tests"][-3:]
    model.frame(noise["square"], square)
    results["square"] = score(noise["square"], square, 0)
    model.frame([], blank)
    model.frame(next(iter(page.values())), copy)
    counts.update(model.counts)
    return results


def audit(rows, x):
    seen = set(product(VIEWS_ALL, ARMS))
    counts = Counter()
    tables = {
        source + "-" + k: {mode: Counter() for mode in (*TAGS, "square")}
        for source in ("desktop", "raster")
        for k in ARMS
    }
    for row in rows:
        meta = row["description"]
        n, k = meta["seed"], meta["name"]
        source, view = VIEWS_ALL[n]
        seen.remove(((source, view), k))
        (item,) = row["records"]
        scores = view_scores(source, view, k, item["response"], counts)
        if scores != x["views"][source + "-" + view][k]:
            raise ValueError("different field or electrode measurements")
        for label, values in scores.items():
            tables[source + "-" + k][label.split("-")[0]].update(values)
    if seen or tables != x["means"]:
        raise ValueError("missing trial or incorrect totals")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
