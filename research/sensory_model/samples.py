"""Stimulus generation and scoring. No expected response is stored in either checkpoint."""

import random
from itertools import combinations, product
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_organization.alignment import shift
from sensory_organization.foreground import raw
from sensory_organization.selection import parts
from sensory_organization.trials import TRAIN, bank, targets

from .glyph_inputs import ALL
from .model import Model, compute, field
from .practice_order import SCHEDULES, weave
from .questions import PAIRS, picture
from .retina import DUAL, layout

DEFAULT_SEED = 30530
SIGNS = "imcx"
QUESTIONS = "wg"


def teaching(seed, world, *, offset=0, blocks=2, alternate=False, questions=QUESTIONS):
    if questions not in PAIRS:
        raise ValueError("Unbekanntes Fragepaar.")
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
            first = picture(v, questions[query], False)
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


def curriculum(seed, world, questions, practice):
    """Keep the original shuffle within each stream through the last example."""
    if questions not in PAIRS[1:] or practice not in SCHEDULES:
        raise ValueError("Für den Übungsplan ein neues Fragepaar und eine gültige Folge wählen.")
    first = teaching(seed, world)
    second = teaching(seed, 1 - world, questions=questions, offset=2)
    new = teaching(seed, 1 - world, questions=questions, offset=4)
    if practice == "short":
        return first + second + new
    if practice == "long":
        return first + second + new + teaching(seed, 1 - world, questions=questions, offset=6)
    old = teaching(seed, world, offset=6)
    return first + second + weave(old, new, SCHEDULES[practice])


def distractors(view, dx, dy, pixels, near):
    """Keep the original first nine locations. Move the near patch with the cursor."""
    if near:
        cursor = raw("stimuli")[view, "h"]
        x = min(p % 1280 for p, _ in cursor) - 3 + dx
        y = min(p // 1280 for p, _ in cursor) + 6 + dy
    else:
        x, y = 16, 16
    coords = [(0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (2, 1), (0, 2), (1, 2), (2, 2)]
    if near:
        coords.extend((j % 3, 3 + j // 3) for j in range(8))
    else:
        coords.extend((3 + j % 2, j // 2) for j in range(6))
        coords.extend(((0, 3), (1, 3)))
    for i, j in coords[:pixels]:
        if not (0 <= x + i < 1280 and 0 <= y + j < 800):
            raise ValueError("Zusatzpixel außerhalb des Bildes.")
        yield x + i + 1280 * (y + j)


def stimulation(view, sequence, motion, offsets, *, delays=(0, 0), pixels=0, near=False):
    if (
        len(sequence) != 3
        or len(motion) != 3
        or set(motion) - set("01")
        or set(sequence) - set("imcxwghry-" + ALL)
    ):
        raise ValueError("Drei verfügbare Zeichen und drei Bits für die Cursorbewegung angeben.")
    first, second = delays
    if type(pixels) is not int or not 0 <= pixels <= 17:
        raise ValueError("Zwischen 0 und 17 zusätzliche Pixel angeben.")
    if near and not pixels:
        raise ValueError("Für Störungen am Rand mindestens ein Zusatzpixel angeben.")
    if type(first) is not int or type(second) is not int:
        raise ValueError("Die Verschiebungen müssen ganze Mikrosekunden sein.")
    times = (0, 2400 + first, 3600 + second)
    if times[1] < 300 or times[2] - times[1] < 300 or times[2] > 10000:
        raise ValueError(
            "Bildzeiten müssen mindestens 300 µs auseinanderliegen und spätestens bei 10.000 µs enden."
        )
    frames = []
    for k, t, b, (dx, dy) in zip(sequence, times, motion, offsets, strict=True):
        image = picture(view, k, b == "1")
        moved = shift(image, dx, dy)
        if pixels and moved:
            ids = {p for p, _ in moved}
            for position in distractors(view, dx, dy, pixels, near):
                if position in ids:
                    raise ValueError("Zusatzpixel überdeckt die verschobene Vorlage.")
                moved.append([position, [255] * 3])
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
    *,
    questions=QUESTIONS,
    question_memory=None,
    regional=False,
    extra_views=(),
    full_cue=False,
    timing_tissue=None,
):
    images = [raw("stimuli")[v, "h"] for v in (view, *extra_views)]
    fragmented = fragmented or full_cue or timing_tissue is not None
    buffered = buffered or fragmented
    continuous = continuous or retina is not None or question_memory is not None
    return Model.fit(
        binary,
        dest,
        seed,
        teaching(seed, world, questions=questions),
        images,
        regulator=regulator or continuous or selective or buffered,
        continuous=continuous or selective or buffered,
        selective=selective,
        buffered=buffered,
        fragmented=fragmented,
        full_cue=full_cue,
        timing_tissue=timing_tissue,
        retina=retina,
        question_memory=question_memory,
        regional=regional,
    )


def panel(view, *, delays=(0, 0), pixels=0, near=False):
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
            near=near,
        )
        yield pair, query, trial


def checks(view, *, delays=(0, 0), pixels=0, near=False):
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
                near=near,
            ),
        )


def reference(binary, view, retina):
    """Measure clean pictures only for scoring, independently of training and prediction."""
    signs = SIGNS + "hry"
    if retina in (None, "local"):
        return {k: list(bank("still")[view, k]) for k in signs}
    images = [raw("still")[view, k] for k in signs]
    request = field([], images, retina="dual" if retina in DUAL else layout(retina))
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
    full_cue=False,
    timing_tissue=None,
    timing_test=None,
    delays=(0, 0),
    retina=None,
    pixels=0,
    near=False,
    question_memory=None,
    regional=False,
):
    if timing_test and delays != (0, 0):
        raise ValueError(
            "Der Zeittest erzeugt seine eigenen Abweichungen. Die Bildzeiten müssen unverändert bleiben."
        )
    fragmented = fragmented or full_cue or timing_tissue is not None
    buffered = buffered or fragmented
    continuous = (
        continuous or selective or buffered or retina is not None or question_memory is not None
    )
    cases = list(panel(view, delays=delays, pixels=pixels, near=near))
    extras = list(checks(view, delays=delays, pixels=pixels, near=near))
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
                full_cue=full_cue,
                timing_tissue=timing_tissue,
                question_memory=question_memory,
                regional=regional,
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
        **({"full_cue": True} if full_cue else {}),
        **(timing_tissue.manifest() if timing_tissue is not None else {}),
        "timing_test": timing_test,
        **({"retina": retina} if retina is not None else {}),
        **({"question_memory": question_memory} if question_memory is not None else {}),
        **({"regional": True} if regional else {}),
        **({"pixels": pixels} if pixels else {}),
        **({"near": True} if near else {}),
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
