"""Stimulus generation and scoring. No expected response is stored in either checkpoint."""

import random
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_organization.alignment import shift
from sensory_organization.foreground import raw
from sensory_organization.selection import parts
from sensory_organization.trials import TRAIN, bank, targets

from .model import Model

DEFAULT_SEED = 30530
SIGNS = "imcx"
QUESTIONS = "wg"


def teaching(seed, world):
    address = targets(seed, 0)
    rng = random.Random(f"selection/{seed}")
    lessons = []
    for _ in range(2):
        block = []
        for v, letter, slot, query in parts(TRAIN):
            first = raw("still")[v, QUESTIONS[query]]
            second = raw("still")[v, SIGNS[letter]]
            block.append(
                {
                    "frames": [
                        {"at": 0, "changes": first},
                        {"at": 2400 + slot * 1200, "changes": second},
                    ],
                    "effect": address[letter] if slot == (query ^ world) else None,
                }
            )
        rng.shuffle(block)
        lessons.extend(block)
    return lessons


def stimulation(view, sequence, motion, offsets):
    if (
        len(sequence) != 3
        or len(motion) != 3
        or set(motion) - set("01")
        or set(sequence) - set("imcxwghry-")
    ):
        raise ValueError(
            "Drei Zeichen aus imcxwghry- und drei Bits für die Cursorbewegung angeben."
        )
    frames = []
    for k, t, b, (dx, dy) in zip(sequence, (0, 2400, 3600), motion, offsets, strict=True):
        image = raw("stimuli" if b == "1" else "still")[view, k]
        frames.append({"at": t, "changes": shift(image, dx, dy)})
    return {"frames": frames}


def fit_example(binary, dest, view, seed, world):
    one = [raw("stimuli")[view, "h"]]
    return Model.fit(binary, dest, seed, teaching(seed, world), one)


def panel(view):
    for (a, b), reverse, query, flags in product(
        combinations(SIGNS, 2), range(2), range(2), product("01", repeat=3)
    ):
        pair = b + a if reverse else a + b
        # The three displacements vary within the same query. There is no
        # shared host correction and no offset field in the input records.
        trial = stimulation(view, QUESTIONS[query] + pair, flags, [(1, -1), (-1, 0), (0, 1)])
        yield pair, query, trial


def demonstrate(binary, view, seed):
    cases = list(panel(view))
    inputs = [t[-1] for t in cases] + [{"frames": []}]
    ports = targets(seed, 0)
    rows = []
    with TemporaryDirectory() as tmp:
        for w in (0, 1):
            folder = Path(tmp) / str(w)
            fit_example(binary, folder, view, seed, w)
            samples = Model.load(folder, binary).predict(inputs)
            if samples[-1]["state"] != "silent" or samples[-1]["electrodes"]:
                raise ValueError("Aktivität ohne Bildreiz.")
            rows.append(samples[:-1])
    correct = 0
    exact = 0
    full = []
    for i, (pair, q, _) in enumerate(cases):
        ok = True
        for w, row in enumerate(rows):
            key = pair[q ^ w]
            hit = row[i]["motor"] == ports[SIGNS.index(key)]
            correct += hit
            ok = ok and hit
            exact += row[i]["electrodes"] == list(bank("still")[view, key])
        full.append(ok)
    return {
        "seed": seed,
        "view": view,
        "decisions": len(cases) * 2,
        "correct": correct,
        "routed": exact,
        "pairs": len(full) // 32,
        "complete": sum(all(full[j : j + 32]) for j in range(0, len(full), 32)),
        "example_wim": [row[7] for row in rows],
        "ports": dict(zip(SIGNS, ports, strict=True)),
    }
