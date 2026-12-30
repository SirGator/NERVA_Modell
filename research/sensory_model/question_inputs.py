"""Measure both questions and the remaining images through the same retinal projection."""

from functools import cache

from sensory_organization.trials import NOVEL, TRAIN, bank

from .dual_pilot import combine
from .glyph_inputs import ALL, QUESTIONS, inputs
from .reacquisition import PANEL
from .spatial import measure, picture_bank, signed

FIELDS = {"dual": ("paired", "legacy"), "dual-reverse": ("legacy", "paired")}


@cache
def raster_questions(layout, pair):
    if len(pair) != 2 or pair[0] == pair[1] or set(pair) - set(ALL):
        raise ValueError("two different rasterized questions required")
    return {
        (v, k): tuple(measure(signed(inputs()[v][letter]), layout))
        for v in TRAIN + NOVEL
        for k, letter in zip("wg", pair, strict=True)
    }


def question_pair(seed, spec):
    if "question_pairs" not in spec:
        return QUESTIONS
    settings = spec["question_pairs"]
    pairs = settings["pairs"]
    return pairs[(seed - settings["start"]) % len(pairs)]


@cache
def measurement(layout, flip, pair=QUESTIONS):
    if layout in FIELDS:
        primary, other = FIELDS[layout]
        selected = combine(primary, other)
        a, b = (raster_questions(field, pair) for field in (primary, other))
        new = {i: a[i] + tuple(128 + j for j in b[i]) for i in a}
    else:
        selected = picture_bank(layout)
        new = raster_questions(layout, pair)
    original = bank("still")
    images = {}
    questions = {}
    for v in TRAIN + NOVEL:
        for i, k in enumerate("wg"):
            q = original[v, k]
            questions[q] = selected[v, k], new[v, "wg"[i ^ flip]]
            for c in "imcxhry":
                key = q, original[v, c]
                if images.setdefault(key, selected[v, c]) != selected[v, c]:
                    raise ValueError("ambiguous image index")
    if len(questions) != 12:
        raise ValueError("ambiguous measurement")
    return questions, images


def remeasure(setup, spec):
    # The original index recovers the source recording, including the
    # view when two images happened to yield identical local electrodes.
    questions, images = measurement(
        spec["layout"], spec["flip"], question_pair(setup["seed"], spec)
    )

    def change(row):
        q = row["cue"]
        if not q:
            return row
        return row | {
            "cue": questions[q][0],
            "frames": [t | {"cue": images[q, t["cue"]]} for t in row["frames"]],
        }

    tests = setup["probes"].copy()
    for i in PANEL:
        tests[i] = change(tests[i])
    return setup | {"lessons": list(map(change, setup["lessons"])), "probes": tests}
