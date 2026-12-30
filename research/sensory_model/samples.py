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


def teaching(seed, world, *, offset=0, blocks=2, alternate=False):
    if offset < 0 or blocks <= 0 or world not in (0, 1):
        raise ValueError(
            "Erwartet werden eine nichtnegative Startposition, mindestens ein Übungsblock und eine der beiden Bedeutungen."
        )
    address = targets(seed, 3 if alternate else 0)
    rng = random.Random(f"selection/{seed}")
    lessons = []
    for _ in range(offset):
        # Consume exactly the same random draws as in preceding complete blocks.
        rng.shuffle(list(range(48)))
    for _ in range(blocks):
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


def fit_example(
    binary, dest, view, seed, world, regulator=False, continuous=False, selective=False
):
    one = [raw("stimuli")[view, "h"]]
    return Model.fit(
        binary,
        dest,
        seed,
        teaching(seed, world),
        one,
        regulator=regulator or continuous or selective,
        continuous=continuous or selective,
        selective=selective,
    )


def panel(view):
    for (a, b), reverse, query, flags in product(
        combinations(SIGNS, 2), range(2), range(2), product("01", repeat=3)
    ):
        pair = b + a if reverse else a + b
        # The three displacements vary within the same query. There is no
        # shared host correction and no offset field in the input records.
        trial = stimulation(view, QUESTIONS[query] + pair, flags, [(1, -1), (-1, 0), (0, 1)])
        yield pair, query, trial


def checks(view):
    pairs = [k + "-" for k in SIGNS] + ["-" + k for k in SIGNS] + ["ry", "yr"]
    for pair, query in product(pairs, (0, 1)):
        yield (
            pair,
            query,
            stimulation(view, QUESTIONS[query] + pair, "111", [(1, -1), (-1, 0), (0, 1)]),
        )


def demonstrate(binary, view, seed, regulator=False, continuous=False, selective=False):
    continuous = continuous or selective
    cases = list(panel(view))
    extras = list(checks(view))
    inputs = [t[-1] for t in cases + extras] + [{"frames": []}]
    ports = targets(seed, 0)
    rows = []
    with TemporaryDirectory() as tmp:
        for w in (0, 1):
            folder = Path(tmp) / str(w)
            fit_example(binary, folder, view, seed, w, regulator, continuous, selective)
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
    absent = present = routed = active = silent = 0
    for i, (pair, q, _) in enumerate(extras, len(cases)):
        for w, row in enumerate(rows):
            key = pair[q ^ w]
            if key == "-":
                absent += row[i]["state"] == "silent"
            elif key in SIGNS:
                present += row[i]["motor"] == ports[SIGNS.index(key)]
            else:
                routed += row[i]["electrodes"] == list(bank("still")[view, key])
                active += row[i]["state"] == "active"
                silent += row[i]["state"] == "silent"
    return {
        "seed": seed,
        "view": view,
        "regulator": regulator or continuous,
        "continuous": continuous,
        "selective": selective,
        "decisions": len(cases) * 2,
        "correct": correct,
        "routed": exact,
        "pairs": len(full) // 32,
        "complete": sum(all(full[j : j + 32]) for j in range(0, len(full), 32)),
        "single": {"per_condition": 16, "present_correct": present, "absent_silent": absent},
        "untrained": {
            "decisions": 8,
            "routed": routed,
            "active": active,
            "silent": silent,
            "tie": 8 - active - silent,
        },
        "example_wim": [row[7] for row in rows],
        "ports": dict(zip(SIGNS, ports, strict=True)),
    }
