"""Balanced physical inputs and separate scoring labels for the coupled sensory graph."""

import random
from itertools import product

from sensory_organization import temporal
from sensory_organization.trials import NOVEL, TRAIN, bank, targets

from .regulation import regulated

KINDS = ("clean", "weak", "late", "absent")
ORDERS = ("im", "mi")
TIMES = (2400, 3600)


def build(seed, *, transfer=False):
    """Return a native request and aligned labels. Only the request goes to the simulator."""
    world = seed % 2
    job = temporal.build(seed, world, regulated())
    images = bank("still")
    wires = list(range(32))
    random.Random(f"coupled/senses/{seed}").shuffle(wires)
    job["outputs"] = targets(seed, 0)[:2]
    job["senses"] = [wires[:16], wires[16:]]

    # The same letter in the same view loses the same six electrodes across
    # positions, questions and contexts. No target information enters the mask.
    weakened = {
        (view, letter): tuple(
            sorted(
                random.Random(f"coupled/weak/{seed}/{view}/{letter}").sample(
                    images[view, letter], 18
                )
            )
        )
        for view, letter in product(NOVEL, "im")
    }

    def stimulus(kind, view, order, query, state):
        source = weakened if kind == "weak" else images
        delay = 150 if kind == "late" else 0
        return {
            "cue": images[TRAIN[0], "wg"[query]],
            "frames": [
                {"at": TIMES[slot] + delay, "cue": source[view, letter]}
                for slot, letter in enumerate(ORDERS[order])
                if kind != "absent" or slot != (query ^ world)
            ],
            "context": images[view, "cx"[state]],
        }

    exposure = [
        stimulus("clean", view, order, query, state) | {"state": bool(state)}
        for view, order, query, state, _ in product(TRAIN, range(2), range(2), range(2), range(2))
    ]
    random.Random(f"coupled/exposure/{seed}").shuffle(exposure)
    job["exposure"] = exposure
    job["probes"] = []
    labels = []
    for kind, view, order, query, state in product(KINDS, NOVEL, range(2), range(2), range(2)):
        job["probes"].append(stimulus(kind, view, order, query, state))
        if transfer:
            job["probes"][-1]["cue"] = images[view, "wg"[query]]
        labels.append(
            {
                "kind": kind,
                "view": view,
                "query": query,
                "order": order,
                "state": state,
                "target": None if kind == "absent" else order ^ query ^ world,
            }
        )
    return job, labels
