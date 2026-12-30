"""Cross the recorded and rasterized views with four border positions in the absence of motion."""

from collections import Counter
from functools import cache
from itertools import product

from sensory_organization.alignment import shift
from sensory_organization.foreground import VIEWS as DESKTOP
from sensory_organization.foreground import raw
from sensory_organization.trials import digest

from .cohort import batches, run
from .field_transfer import cursor
from .glyph_inputs import ALL, CHECKSUM, VIEWS, inputs
from .model import field
from .retinal_field import KEYS
from .retinal_support import run_field, verify
from .spatial import measure, signed

REVISION = "e2691510d74d4b013eafbe89b66c70124d74b166"
SIDES = ("left", "top", "right", "bottom")
MODES = ("still", "move", "movenear", "near", *SIDES, "dim", "strip", "line", "sixteen")
PANEL = tuple([("desktop", v) for v in DESKTOP] + [("raster", v) for v in VIEWS])
SEEDS = list(range(len(PANEL)))


def designs():
    selected = {"level": 180, "minimum": 7, "surround": 1.0, "motion": True, "veto": 1.2}
    return {
        k: {"contrast": selected | v, "images": CHECKSUM}
        for k, v in (
            ("disconnected", {"veto": 0.0}),
            ("center", {"surround": 0.0}),
            ("always", {"motion": False}),
            ("lower", {"minimum": 6}),
            ("selected", {}),
        )
    }


def square():
    return [[20496 + x + 1280 * y, [255] * 3] for y, x in product(range(3), repeat=2)]


def shape(h, mode):
    if mode in ("still", "move"):
        return []
    xs = [p % 1280 for p, c in h if c[0] < 0]
    ys = [p // 1280 for p, c in h if c[0] < 0]
    left, right, top, bottom = min(xs) + 1, max(xs) + 1, min(ys) - 1, max(ys) - 1
    x, y = left - 3, top + 6
    level = 179 if mode == "dim" else 255
    width, n, skip = 3, 9, 8
    if mode in SIDES:
        mid_x, mid_y = (left + right) // 2 - 1, (top + bottom) // 2 - 1
        x, y = {
            "left": (left - 3, mid_y),
            "right": (right + 1, mid_y),
            "top": (mid_x, top - 3),
            "bottom": (mid_x, bottom + 1),
        }[mode]
        skip = (0, 2, 8, 6)[SIDES.index(mode)]
        level = 206
    elif mode in ("strip", "line"):
        width = 2 if mode == "strip" else 1
        x = left - width
        n = 8
    elif mode == "sixteen":
        x, y, width, n, skip = 16, 16, 5, 16, -1
    elif mode not in ("near", "movenear", "dim"):
        raise ValueError("unapproved distractor")
    return [[x + i % width + 1280 * (y + i // width), [level] * 3] for i in range(n) if i != skip]


@cache
def scenes(n):
    source, v = PANEL[n]
    raster = source == "raster"
    h = cursor(v, "") if raster else raw("stimuli")[v, "h"]
    clean = (
        {k: inputs()[v][k] for k in sorted(ALL)}
        if raster
        else {k: raw("still")[v, k] for k in KEYS}
    )
    motion = {k: cursor(v, k) if raster else raw("stimuli")[v, k] for k in clean}
    frames = []
    for mode, k in product(MODES, clean):
        if mode == "still":
            frame = clean[k]
        else:
            base = motion if mode in ("move", "movenear") else clean
            frame = shift(base[k], 1, -1) + shape(h, mode)
        if len(dict(frame)) != len(frame):
            raise ValueError("overlapping inputs")
        frames.append(frame)
    if set(clean) != set(ALL if raster else KEYS):
        raise ValueError("incorrect alphabet")
    return h, clean, frames + [square(), [], frames[0]]


def trial(n, spec):
    if spec["images"] != CHECKSUM:
        raise ValueError("changed image archive")
    h, _, frames = scenes(n)
    job = field([h], frames, retina="dual-focused")
    job["settings"]["support"]["contrast"] = spec["contrast"]
    return job


def check(n, spec, records):
    return verify(trial(n, spec), records)


def capture(binary, seed, spec):
    return run_field(binary, trial(seed, spec))


def metrics(z, clean):
    def score(pixels, offset, t):
        base = signed(pixels)
        target = {p + offset for p in base}
        actual = set(t["supported"])
        a = measure(base, "paired")
        b = [128 + i for i in measure(base, "legacy")]
        return {
            "field": target == actual,
            "exact": t["cue"] == a + b,
            "passed": target == actual and t["cue"] == a + b,
            "added": len(actual - target),
            "lost": len(target - actual),
        }

    tests = z["tests"]
    labels = product(MODES, clean)
    cases = {
        mode + "-" + k: score(clean[k], 0 if mode == "still" else -1279, t)
        for (mode, k), t in zip(labels, tests[:-3], strict=True)
    }
    cases["square"] = score(square(), 0, tests[-3])
    return cases


def report(rows):
    groups = {}
    totals = {}
    for n, block in batches(rows):
        if len(groups) != n:
            raise ValueError("missing view")
        source, v = PANEL[n]
        panel = {}
        shapes = set()
        _, clean, _ = scenes(n)
        for row in block:
            meta = row["description"]
            k = meta["name"]
            z = check(n, meta["spec"], row["records"])
            shapes.add(
                digest(
                    [z[j] for j in ("cells", "contacts", "pixels", "weights", "centers")]
                    + [t["signal"] for t in z["tests"]]
                )
            )
            values = metrics(z, clean)
            panel[k] = values
            table = totals.setdefault(source + "-" + k, {m: Counter() for m in (*MODES, "square")})
            for label, counts in values.items():
                table[label.split("-")[0]].update(counts)
        if len(shapes) != 1 or set(panel) != set(designs()):
            raise ValueError("changed contact count, prediction or residuals")
        groups[source + "-" + v] = panel
    return {"views": groups, "means": totals}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
