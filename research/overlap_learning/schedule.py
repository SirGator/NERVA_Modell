"""Generate physical stimuli separately from labels and the Rust substrate."""

from itertools import product
from random import Random

from link_learning.schedule import assignments
from link_learning.schedule import request as reference

LEVELS = range(0, 17, 2)
GAINS = (21, 29, 37, 45, 55, 67, 80)


def layout(family, geometry, k):
    if geometry in ("all", "x"):
        return assignments(family, k, geometry == "x")
    groups, maps, order = assignments(family)
    size = 8 if geometry == "eight" else 12
    if geometry not in ("eight", "twelve", "noise") or not 0 <= k <= 4 * (16 - size):
        raise ValueError("geometry")
    for layer in groups:
        free = [site for sites in layer for site in sites[size:]]
        for j, g in enumerate(layer):
            layer[j] = g[:size] + (free[:k] if geometry != "noise" else [])
    return groups, maps, order


def settings(s):
    return {
        "plus": s["plus"] / 1000,
        "cost": 0.012 if s["arm"] in ("local", "charge", "scramble") else 0.0,
        "depression": s["arm"] == "short",
    }


def request(s):
    seed, family, k, geo = s["seed"], s["family"], s["k"], s["geometry"]
    if s["series"] == "bridge":
        job, tags = reference(seed, family, "learn", k, geo == "x")
        for f in job["frames"]:
            f["amplitude"] = 1.6
        job["settings"] = settings(s)
        return job, tags
    groups, maps, order = layout(family, geo, k)
    free = []
    if geo == "noise":
        raw = assignments(family)[0]
        free = [[cell for g in row for cell in g[12:]] for row in raw]
    backgrounds = [Random(family * 100 + 61), Random(family * 100 + 62)]
    frames, tags = [], []

    def sites(b, j, probe):
        return groups[b][j] + (backgrounds[probe].sample(free[b], 4) if free else [])

    def add(pulses, tag=None, amplitude=1.6):
        frames.append(
            {"pulses": pulses, "probe": tag is not None, "cut": [], "amplitude": amplitude}
        )
        tags.append(tag)

    def probes(step):
        for start, i in product(range(3), range(4)):
            g = sites(start, i, True)
            for view in ("clean", "omit", "spread"):
                removed = {"clean": (), "omit": range(4), "spread": range(0, len(g), 4)}[view]
                cue = [(1000, j) for n, j in enumerate(g) if n not in removed]
                add(cue, (step, start, i, view), (25.6 if view == "clean" else 19.2) / len(cue))
        add([], (step, 0, 0, "empty"))

    probes(0)
    for b in range(3):
        for rep, stimuli in enumerate(order[b]):
            for i in stimuli:
                offset = rep % 4 if s["arm"] == "scramble" else 0
                x = sites(b, i, False)
                y = sites(b + 1, (maps[b][i] + offset) % 4, False)
                if len(x) != len(y):
                    raise ValueError("unbalanced pulses")
                add([(1000, j) for j in x] + [(3000, j) for j in y], amplitude=25.6 / len(x))
        add([])
        add([])
        probes(b + 1)
    for _ in range(8):
        add([])
    probes(4)
    return {
        "seed": seed,
        "plastic": s["arm"] != "frozen",
        "settings": settings(s),
        "frames": frames,
    }, tags


def variants(series, matches):
    if series == "bridge":
        for k, x in [(0, False), (4, True), (8, True), (4, False), (8, False)]:
            yield "x" if x else "all", k, "ref", 37
        return
    if series == "calibration":
        for k, g in product(LEVELS, GAINS):
            yield "all", k, "pair", g
        yield "all", 4, "local", 55
        return
    if series == "screen":
        for k in LEVELS:
            yield "all", k, "ref", 37
            yield "all", k, "local", 55
            yield "all", k, "level", matches[str(k)]
            if k:
                yield "x", k, "ref", 37
            if k != 8:
                yield "eight", k, "ref", 37
        yield "twelve", 2, "ref", 37
    else:
        yield "all", 0, "ref", 37
        yield "x", 4, "ref", 37
        for k in (4, 8):
            yield "all", k, "ref", 37
            yield "all", k, "local", 55
    yield "twelve", 0, "ref", 37
    yield "noise", 4, "ref", 37
    for arm, g in [
        ("high", 55),
        ("charge", 37),
        ("matched", matches["local"]),
        ("short", 37),
        ("frozen", 37),
        ("scramble", 55),
    ]:
        yield "all", 4, arm, g


def design(series, matches=None):
    nets, families = {
        "bridge": ([80601], [8601]),
        "calibration": (range(82001, 82004), range(8201, 8203)),
        "screen": (range(82101, 82105), range(8211, 8214)),
        "one": (range(82201, 82207), range(8221, 8224)),
        "two": (range(82301, 82307), range(8231, 8234)),
    }[series]
    for seed, family, (geo, k, arm, g) in product(nets, families, variants(series, matches)):
        yield {
            "id": f"{series}-{seed}-{family}-{geo}-{k}-{arm}-{g}",
            "series": series,
            "seed": seed,
            "family": family,
            "geometry": geo,
            "k": k,
            "arm": arm,
            "plus": g,
        }
