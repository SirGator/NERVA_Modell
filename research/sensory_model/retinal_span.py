"""Cross the radius and convergence of one neural layer with the earlier alignment veto."""

from itertools import product

from sensory_organization.alignment import shift
from sensory_organization.foreground import VIEWS, raw

from .cohort import run
from .model import field
from .retinal_field import KEYS, SEEDS
from .retinal_support import compare, run_field, verify

REVISION = "d1748a0f95255430eaad97a599f1a3379e1e7093"
MODES = (
    "still",
    "move",
    "pair",
    "trio",
    "four",
    "seven",
    "minus",
    "eight",
    "nine",
    "quiet7",
    "quiet8",
    "spread",
)


def tissue(extent, threshold, veto=0.03, inner=1):
    return {
        "veto": veto,
        "support": {
            "span": {"radius": 4, "inner": inner, "outer": extent},
            "center": 1.0 - (threshold - 0.5) * 0.01,
            "lateral": 0.01,
            "restore": True,
            "learn": False,
        },
    }


def designs():
    return {
        "near_strict": tissue(1, 2, 0.1),
        "near": tissue(1, 2),
        "near8": tissue(1, 8),
        "wide2": tissue(4, 2),
        "wide": tissue(4, 8),
        "wide_strict": tissue(4, 8, 0.1),
        "medium": tissue(3, 8),
        "annulus": tissue(4, 8, inner=2),
    }


def noise(_view, mode):
    if mode in ("still", "move"):
        return []
    offsets = (0, 1, 1280, 1281, 2, 1282, 2560, 2561, 2562)
    if mode == "spread":
        return [[20496 + 10 * i, [255] * 3] for i in range(8)]
    n = {
        "pair": 2,
        "trio": 3,
        "four": 4,
        "seven": 7,
        "minus": 7,
        "eight": 8,
        "nine": 9,
        "quiet7": 7,
        "quiet8": 8,
    }[mode]
    return [[20496 + p, [-255 if mode == "minus" else 255] * 3] for p in offsets[:n]]


def trial(index, spec):
    view = VIEWS[index]
    items = []
    for mode, c in product(MODES, KEYS):
        if mode == "still":
            frame = raw("still")[view, c]
        else:
            image = "still" if mode.startswith("quiet") else "stimuli"
            frame = shift(raw(image)[view, c], 1, -1) + noise(view, mode)
        items.append(frame)
    job = field([raw("stimuli")[view, "h"]], items + [[], items[0]])
    job["settings"].update(spatial="paired", support=spec["support"])
    job["settings"]["alignment"]["veto"] = spec["veto"]
    return job


def check(index, spec, records):
    return verify(trial(index, spec), records)


def capture(binary, index, spec):
    return run_field(binary, trial(index, spec))


def report(rows):
    return compare(rows, designs(), MODES, check, noise)


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
