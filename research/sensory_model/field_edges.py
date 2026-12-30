"""Directional inhibition on shifted RGB patches of either sign and two unseen shapes."""

from collections import Counter
from functools import cache
from itertools import product

from sensory_organization.alignment import shift
from sensory_organization.trials import digest

from .cohort import batches, run
from .field_contrast import MODES, PANEL, SEEDS, SIDES, score
from .field_contrast import metrics as earlier
from .field_contrast import scenes as raw
from .glyph_inputs import CHECKSUM
from .model import field
from .retinal_support import run_field, verify

REVISION = "6c070eda2cb3ac38bb1c31c240b948689478e77b"
SHAPES = tuple(product(SIDES, (7, 8), (-1, 1)))
NEW = tuple(f"{k}{n}{'p' if s > 0 else 'n'}" for k, n, s in SHAPES)
SINGLE = ("seven", "eight")


def designs():
    edges = {"faint": 24, "open": True, "weak": True, "solid": True}
    base = {"minimum": 7, "level": 160, "surround": 1.0, "motion": True}
    return {
        label: {
            "contrast": base
            | {"edges": edges | change, "veto": 0.0 if label == "disconnected" else 1.2},
            "images": CHECKSUM,
        }
        for label, change in (
            ("selected", {}),
            ("closed", {"open": False}),
            ("mixed", {"weak": False}),
            ("filled", {"solid": False}),
            ("disconnected", {}),
        )
    }


def patch(h, side, count, sign):
    if (side, count, sign) not in SHAPES:
        raise ValueError("unapproved geometry")
    rows, cols = zip(*(divmod(p, 1280) for p, rgb in h if sum(rgb) < 0), strict=True)
    mid_x = (min(cols) + max(cols)) // 2 + 1
    mid_y = (min(rows) + max(rows)) // 2 + 3
    x, y = {
        "left": (min(cols) - 3, mid_y),
        "right": (max(cols) + 1, mid_y),
        "top": (mid_x, min(rows) - 1),
        "bottom": (mid_x, max(rows) + 3),
    }[side]
    gap = {"left": (1, 0), "right": (-1, 0), "top": (0, 1), "bottom": (0, -1)}
    holes = {(-1, -1), (1, 1)} if count == 7 else {gap[side]}
    return [
        [x + i + 1280 * (y + j), [sign * k for k in (162, 192, 226)]]
        for j, i in product((-1, 0, 1), repeat=2)
        if (i, j) not in holes
    ]


@cache
def scenes(n):
    h, book, original = raw(n)
    frames = original[:-3]
    for side, count, sign in SHAPES:
        noise = patch(h, side, count, sign)
        for letter in book.values():
            image = shift(letter, -1, 1) + noise
            if len(image) != len(dict(image)):
                raise ValueError("overlay masks true mark")
            frames.append(image)
    single = [patch(h, "left", count, 1) for count in (7, 8)]
    return h, book, frames + single + original[-3:]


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


def metrics(z, n):
    _, book, frames = scenes(n)
    tests = z["tests"]
    cut = len(book) * len(MODES)
    scores = earlier({"tests": tests[:cut] + tests[-3:]}, book)

    for (mode, k), test in zip(product(NEW, book), tests[cut:-5], strict=True):
        scores[mode + "-" + k] = score(book[k], 1279, test)
    for mode, img, test in zip(SINGLE, frames[-5:-3], tests[-5:-3], strict=True):
        scores[mode] = score(img, 0, test)
    return scores


def report(rows):
    views = {}
    totals = {}
    for n, block in batches(rows):
        source, view = PANEL[n]
        panel = {}
        shared = set()
        for row in block:
            meta = row["description"]
            k = meta["name"]
            z = check(n, meta["spec"], row["records"])
            shared.add(
                digest(
                    [z[j] for j in ("cells", "contacts", "pixels", "weights", "centers")]
                    + [t["signal"] for t in z["tests"]]
                )
            )
            values = metrics(z, n)
            panel[k] = values
            table = totals.setdefault(
                source + "-" + k, {j: Counter() for j in (*MODES, *NEW, *SINGLE, "square")}
            )
            for label, counts in values.items():
                table[label.split("-")[0]].update(counts)
        if len(shared) != 1 or set(panel) != set(designs()):
            raise ValueError("different residuals, predictor or number of connections")
        views[source + "-" + view] = panel
    return {"views": views, "means": totals}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
