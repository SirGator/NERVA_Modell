"""Randomized, unmarked image onsets. No frame identity is sent to the simulation."""

import random
from collections import defaultdict

from sensory_organization.trials import NOVEL, bank

MODES = ("nominal", "varied", "edge", "overload")


def perturb(probe, seed, index, mode):
    if mode not in MODES[1:]:
        raise ValueError("unrecognized fragment condition")
    rng = random.Random(f"timing/{seed}/{index}")
    start = rng.randint(1200, 2200)
    lag = rng.randint(150, 230)
    end = rng.randint(320, 440)
    first = rng.randint(9, 11)
    second = first + rng.randint(8, 9)
    cue = list(probe["cue"])
    rng.shuffle(cue)
    selection = rng.choice((range(128), bank("still")[rng.choice(NOVEL), rng.choice("hry")]))
    precursor = rng.sample(selection, 13)
    # Draw once, then vary the prefix without changing the later images.
    size = rng.randint(1, 12)
    take = {"varied": size, "edge": 12, "overload": 13}[mode]
    frames = defaultdict(list)
    frames[start] = sorted(cue[:first])
    frames[start + lag] = sorted(cue[first:second])
    frames[start + end] = sorted(cue[second:])
    for image in probe["frames"]:
        for electrode in image["cue"]:
            delta = rng.randint(-400, -330 if mode == "edge" else 400)
            frames[start + image["at"] + delta].append(electrode)
    return {
        "cue": sorted(precursor[:take]),
        "frames": [{"at": t, "cue": sorted(v)} for t, v in sorted(frames.items())],
    }
