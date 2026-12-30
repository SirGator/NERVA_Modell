"""What reaches both visual fields when the measured cursor moves or stays still?"""

from functools import cache
from itertools import product

from sensory_organization.foreground import VIEWS, raw

from .cohort import run
from .model import field
from .retinal_field import KEYS, SEEDS
from .retinal_support import compare, run_field, verify
from .samples import distractors, stimulation

REVISION = "650158244bee33a6dd6e3e08b8873f8548a8e38b"
SIZES = {"clean": 0, "near": 8, "far": 8, "sixteen": 16, "seventeen": 17}
MODES = ("still", *(f"{prefix}{kind}" for prefix, kind in product(("move", "rest"), SIZES)))


def designs():
    return {
        "wide": {"veto": 0.03, "focus": "disconnected"},
        "off": {"veto": 0.015, "focus": "disconnected"},
        "focus": {"veto": 0.015, "focus": "opposite"},
    }


def noise(view, mode):
    if mode == "still":
        return []
    kind = mode[4:]
    return [[q, [255] * 3] for q in distractors(view, 1, -1, SIZES[kind], kind == "near")]


@cache
def scenes(view):
    out = []
    for mode, c in product(MODES, KEYS):
        if mode == "still":
            out.append(raw("still")[view, c])
            continue
        moved = mode.startswith("move")
        name = mode[4:]
        test = stimulation(
            view,
            c + "--",
            "100" if moved else "000",
            [(1, -1)] * 3,
            pixels=SIZES[name],
            near=name == "near",
        )
        out.append(test["frames"][0]["changes"])
    return out + [[], out[0]]


def trial(n, spec):
    view = VIEWS[n]
    job = field([raw("stimuli")[view, "h"]], scenes(view), retina="dual-focused")
    job["settings"]["alignment"]["veto"] = spec["veto"]
    job["settings"]["support"]["focus"] = spec["focus"]
    return job


def check(n, spec, records):
    return verify(trial(n, spec), records)


def capture(binary, seed, spec):
    return run_field(binary, trial(seed, spec))


def report(rows):
    return compare(rows, designs(), MODES, check, noise)


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
