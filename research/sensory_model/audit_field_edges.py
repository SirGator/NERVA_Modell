"""Independently place the two signed patches and replay the four directional pathways."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_field_contrast import TAGS, VIEWS_ALL, patches, score, stimuli
from .audit_field_transfer import WIDE
from .cohort import records
from .support_replay import Supported

ARMS = ("selected", "closed", "mixed", "filled", "disconnected")
END = ("seven", "eight", "square")
ROOT = Path(__file__).parent / "results"


def shapes(frame):
    # Shift the cursor rectangle along with the source image, then measure
    # the new displacement from the center of the appropriate edge.
    coords = [divmod(p + 1279, 1280) for p, rgb in frame if min(rgb) < 0]
    ys, xs = zip(*coords, strict=True)
    mid_x = (min(xs) + max(xs)) // 2 + 2
    mid_y = (min(ys) + max(ys)) // 2 + 2
    # Corner of a 3x3 box, and the index of the missing pixel next to the mark.
    origins = {
        "left": (min(xs) - 3, mid_y - 1, 5),
        "top": (mid_x - 1, min(ys) - 3, 7),
        "right": (max(xs) + 1, mid_y - 1, 3),
        "bottom": (mid_x - 1, max(ys) + 1, 1),
    }
    out = {}
    for side, (x, y, skip) in origins.items():
        for size, holes in ((7, {0, 8}), (8, {skip})):
            for polarity, values in (("n", [-162, -192, -226]), ("p", [162, 192, 226])):
                out[f"{side}{size}{polarity}"] = [
                    (y * 1280 + x + i % 3 + 1280 * (i // 3), values)
                    for i in range(9)
                    if i not in holes
                ]
    return out


def describe(source, view, name, z, counts):
    cfg = z["settings"]
    contrast = {
        "minimum": 7,
        "level": 160,
        "motion": True,
        "surround": 1.0,
        "veto": 0.0 if name == "disconnected" else 1.2,
        "edges": {
            "open": name != "closed",
            "weak": name != "mixed",
            "solid": name != "filled",
            "faint": 24,
        },
    }
    if not (
        same_config(cfg["support"], WIDE | {"focus": "opposite", "contrast": contrast})
        and same_config(cfg["alignment"], {"veto": 0.015, "reverse": False, "center_only": False})
        and cfg["secondary_local"]
        and cfg["spatial"] == "paired"
    ):
        raise ValueError("unapproved edge wiring")
    page, maps, example = stimuli(source, view)
    model = Supported(z, cfg)
    (exposure,) = z["exposure"]
    model.frame(example, exposure, True)
    model.check_weights(z)
    original = patches(example)
    added = shapes(example)
    images = original | added
    results = {}
    for (mode, k), test in zip(product((*TAGS, *added), page), z["tests"][:-5], strict=True):
        base = maps[k] if mode.startswith("move") else page[k]
        shift = 1279 if mode in added else 0 if mode == "still" else -1279
        raw = [(p + shift, rgb) for p, rgb in base] + images[mode]
        if len(dict(raw)) != len(raw):
            raise ValueError("masked letter")
        model.frame(raw, test)
        results[mode + "-" + k] = score(page[k], test, shift)
    for k, target, test in zip(END, ("left7p", "left8p", "square"), z["tests"][-5:-2], strict=True):
        model.frame(images[target], test)
        results[k] = score(images[target], test, 0)
    blank, repeat = z["tests"][-2:]
    model.frame([], blank)
    model.frame(next(iter(page.values())), repeat)
    counts.update(model.counts)
    return results


def audit(rows, x, old):
    pending = set(product(VIEWS_ALL, ARMS))
    counts = Counter()
    tables = {}
    for row in rows:
        meta = row["description"]
        n, name = meta["seed"], meta["name"]
        source, view = VIEWS_ALL[n]
        pending.remove(((source, view), name))
        (item,) = row["records"]
        scores = describe(source, view, name, item["response"], counts)
        key = source + "-" + view
        if scores != x["views"][key][name]:
            raise ValueError("different case scores")
        if name == "disconnected":
            for k, prev in old["views"][key][name].items():
                if prev != scores[k]:
                    raise ValueError("the disconnected control changed an earlier response")
        table = tables.setdefault(source + "-" + name, {})
        for label, values in scores.items():
            table.setdefault(label.split("-")[0], Counter()).update(values)
    if pending or tables != x["means"]:
        raise ValueError("missing trial or different totals")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--previous", type=Path, default=ROOT / "field-contrast-estimates.json.gz")
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates), read(args.previous)))
