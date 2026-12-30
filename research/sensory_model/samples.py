"""Stimulus generation and scoring. No expected response is stored in either checkpoint."""

import random
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_organization.alignment import shift
from sensory_organization.foreground import raw
from sensory_organization.selection import parts
from sensory_organization.trials import TRAIN, bank, targets

from .model import Model, compute, field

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


def stimulation(view, sequence, motion, offsets, *, delays=(0, 0), pixels=0):
    if (
        len(sequence) != 3
        or len(motion) != 3
        or set(motion) - set("01")
        or set(sequence) - set("imcxwghry-")
    ):
        raise ValueError(
            "Drei Zeichen aus imcxwghry- und drei Bits für die Cursorbewegung angeben."
        )
    first, second = delays
    if type(pixels) is not int or not 0 <= pixels <= 9:
        raise ValueError("Zwischen 0 und 9 zusätzliche Pixel angeben.")
    if type(first) is not int or type(second) is not int:
        raise ValueError("Die Verschiebungen müssen ganze Mikrosekunden sein.")
    times = (0, 2400 + first, 3600 + second)
    if times[1] < 300 or times[2] - times[1] < 300 or times[2] > 10000:
        raise ValueError(
            "Bildzeiten müssen mindestens 300 µs auseinanderliegen und spätestens bei 10.000 µs enden."
        )
    frames = []
    for k, t, b, (dx, dy) in zip(sequence, times, motion, offsets, strict=True):
        image = raw("stimuli" if b == "1" else "still")[view, k]
        moved = shift(image, dx, dy)
        if pixels and moved:
            ids = {p for p, _ in moved}
            for d in (0, 1, 1280, 1281, 2, 1282, 2560, 2561, 2562)[:pixels]:
                if 20496 + d in ids:
                    raise ValueError("Zusatzpixel überdeckt die verschobene Vorlage.")
                moved.append([20496 + d, [255] * 3])
        frames.append({"at": t, "changes": moved})
    return {"frames": frames}


def fit_example(
    binary,
    dest,
    view,
    seed,
    world,
    regulator=False,
    continuous=False,
    selective=False,
    buffered=False,
    fragmented=False,
    retina=None,
):
    one = [raw("stimuli")[view, "h"]]
    buffered = buffered or fragmented
    continuous = continuous or retina is not None
    return Model.fit(
        binary,
        dest,
        seed,
        teaching(seed, world),
        one,
        regulator=regulator or continuous or selective or buffered,
        continuous=continuous or selective or buffered,
        selective=selective,
        buffered=buffered,
        fragmented=fragmented,
        retina=retina,
    )


def panel(view, *, delays=(0, 0), pixels=0):
    for (a, b), reverse, query, flags in product(
        combinations(SIGNS, 2), range(2), range(2), product("01", repeat=3)
    ):
        pair = b + a if reverse else a + b
        # The three displacements vary within the same query. There is no
        # shared host correction and no offset field in the input records.
        trial = stimulation(
            view,
            QUESTIONS[query] + pair,
            flags,
            [(1, -1), (-1, 0), (0, 1)],
            delays=delays,
            pixels=pixels,
        )
        yield pair, query, trial


def checks(view, *, delays=(0, 0), pixels=0):
    pairs = [k + "-" for k in SIGNS] + ["-" + k for k in SIGNS] + ["ry", "yr"]
    for pair, query in product(pairs, (0, 1)):
        yield (
            pair,
            query,
            stimulation(
                view,
                QUESTIONS[query] + pair,
                "111",
                [(1, -1), (-1, 0), (0, 1)],
                delays=delays,
                pixels=pixels,
            ),
        )


def reference(binary, view, retina):
    """Measure clean pictures only for scoring, independently of training and prediction."""
    signs = SIGNS + "ry"
    if retina in (None, "local"):
        return {k: list(bank("still")[view, k]) for k in signs}
    images = [raw("still")[view, k] for k in signs]
    request = field([], images, retina="paired" if retina == "supported" else retina)
    result = compute(binary, "--foreground", request)
    return {k: t["cue"] for k, t in zip(signs, result["tests"], strict=True)}


def demonstrate(
    binary,
    view,
    seed,
    regulator=False,
    continuous=False,
    selective=False,
    buffered=False,
    *,
    fragmented=False,
    timing_test=None,
    delays=(0, 0),
    retina=None,
    pixels=0,
):
    if timing_test and delays != (0, 0):
        raise ValueError(
            "Der Zeittest erzeugt seine eigenen Abweichungen. Die Bildzeiten müssen unverändert bleiben."
        )
    buffered = buffered or fragmented
    continuous = continuous or selective or buffered or retina is not None
    cases = list(panel(view, delays=delays, pixels=pixels))
    extras = list(checks(view, delays=delays, pixels=pixels))
    inputs = [t[-1] for t in cases + extras] + [{"frames": []}]
    ports = targets(seed, 0)
    rows = []
    with TemporaryDirectory() as tmp:
        for w in (0, 1):
            folder = Path(tmp) / str(w)
            fit_example(
                binary,
                folder,
                view,
                seed,
                w,
                regulator,
                continuous,
                selective,
                buffered,
                fragmented,
                retina,
            )
            samples = Model.load(folder, binary).predict(inputs, timing_test=timing_test)
            if samples[-1]["state"] != "silent" or samples[-1]["electrodes"]:
                raise ValueError("Aktivität ohne Bildreiz.")
            rows.append(samples[:-1])
    electrode = reference(binary, view, retina)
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
            exact += row[i]["electrodes"] == electrode[key]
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
                routed += row[i]["electrodes"] == electrode[key]
                active += row[i]["state"] == "active"
                silent += row[i]["state"] == "silent"
    return {
        "seed": seed,
        "view": view,
        "regulator": regulator or continuous,
        "continuous": continuous,
        "selective": selective,
        "buffered": buffered,
        "fragmented": fragmented,
        "timing_test": timing_test,
        **({"retina": retina} if retina is not None else {}),
        **({"pixels": pixels} if pixels else {}),
        "offsets_us": list(delays),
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
