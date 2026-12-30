"""Replay all RGB changes and compare equal-budget spatial measurements."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.audit_alignment import Spatial
from sensory_organization.audit_foreground import archive
from sensory_organization.inputs import TEST, TRAIN
from sensory_organization.trials import read

from .cohort import batches, records
from .spatial import measure

VIEWS = TRAIN + TEST
NAMES = ("legacy", "single", "paired", "broad", "focal")
GROUPS = ("still", "move", "off", "on")
LETTERS = "imcxhrywg"


def images(view):
    for group, k in product(GROUPS, LETTERS):
        f = archive("still" if group == "still" else "stimuli")[view, k]["changes"]
        moved = [(p - 1279, rgb) for p, rgb in f] if group != "still" else f.copy()
        if group == "off":
            moved.append((16 * 1280 + 16, [-255, -255, -255]))
        elif group == "on":
            moved.append((16 * 1280 + 16, [255, 255, 255]))
        yield group, k, moved


def simulate(z, v, name, counts):
    cfg = z["settings"]
    if cfg.get("spatial", "legacy") != name:
        raise ValueError("unapproved measurement")
    model = Spatial(z, cfg)

    def frame(image, result, training=False):
        model.frame(image, result, training, electrodes=lambda p, w: measure(p, name, w))

    (start,) = z["exposure"]
    frame(archive("stimuli")[v, "h"]["changes"], start, True)
    model.check_weights(z["weights"])
    out = {}
    ref = {}
    for (group, k, image), test in zip(images(v), z["tests"][:-2], strict=True):
        frame(image, test)
        expected = [p + 1 for p, c in archive("still")[v, k]["changes"] if c[0] >= 48]
        if group != "still":
            expected = [i - 1279 for i in expected]
        if group in ("off", "on"):
            expected.append({"off": -20497, "on": 20497}[group])
        actual = test["cue"]
        if group == "still":
            if set(test["signal"]) != set(expected) or len(actual) != 24:
                raise ValueError("unmatched quiet reference")
            ref[k] = actual
        out[group + "-" + k] = {
            "pulses": len(actual),
            "shared": sum(i in ref[k] for i in actual),
            "field": set(expected) == set(test["signal"]),
            "exact": actual == ref[k],
        }
    frame([], z["tests"][-2])
    frame(archive("still")[v, "i"]["changes"], z["tests"][-1])
    counts.update(model.counts)
    return out


def audit(rows, x):
    counts = Counter()
    ref = {}
    summaries = {k: {g: Counter() for g in GROUPS} for k in NAMES}
    for v, (i, block) in zip(VIEWS, batches(rows), strict=True):
        if VIEWS[i] != v or len(block) != len(NAMES):
            raise ValueError("wrong view")
        tables = {}
        shared = None
        for row in block:
            k = row["description"]["name"]
            (record,) = row["records"]
            z = record["response"]
            current = (
                z["weights"],
                z["pixels"],
                [(q["events"], q["changes"], q["signal"]) for q in z["exposure"] + z["tests"]],
            )
            if shared is None:
                shared = current
            if shared != current:
                raise ValueError("different pre-electrode activity")
            tables[k] = simulate(z, v, k, counts)
            for label, totals in tables[k].items():
                summaries[k][label.split("-")[0]].update(totals)
        if set(tables) != set(NAMES):
            raise ValueError("missing measurement")
        ref[v] = tables
    if ref != x["views"] or summaries != x["means"]:
        raise ValueError("different comparison")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
