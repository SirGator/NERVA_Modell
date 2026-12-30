"""Train full sequences and incomplete visual questions with the same four motor pools."""

import random
from itertools import product
from statistics import mean

from .position import (
    BITS,
    QUESTIONS,
    SYMBOLS,
    VIEWS,
    cases,
    learned,
    performance,
    split,
)
from .position import build as pairs
from .scores import choice
from .trials import NOVEL, TRAIN, bank, digest, run, targets, validate

REVISION = "bc67eaa1416ee45ca902b214cfc39278e902fc31"
PROGRAMS = "FSPYRN"


def parts(views):
    return product(views, range(4), BITS, BITS)


def component(spec, view, letter, slot, query, mode="S"):
    """All events are images. The chosen rule and requested position are absent from this function."""
    eyes = bank(spec.get("source", "still"))
    cue = eyes[view if spec.get("vary_question") else TRAIN[0], QUESTIONS[query]]
    first = spec["prefix"]
    onsets = (first, first + spec["lag"])
    image = eyes[view, SYMBOLS[letter]]
    frames = []
    for i, at in enumerate(onsets):
        if i == slot or mode == "R":
            frames.append({"at": at, "cue": image})
        elif mode == "Y":
            frames.append({"at": at, "cue": eyes[view, "y"]})
    return {"cue": cue, "frames": frames}


def exercises(seed, world, spec, full):
    curriculum = spec["program"]
    if not curriculum or set(curriculum) - set(PROGRAMS):
        raise ValueError("unrecognized practice plan")
    address = targets(seed, 0)
    rng = random.Random(f"selection/{seed}")
    lessons = []
    used = 0
    for kind in curriculum:
        if kind == "F":
            lessons.extend(full[used : used + 48])
            used += 48
            continue
        block = []
        for v, letter, slot, query in parts(TRAIN):
            # S and Y only receive a teacher pulse if the requested slot contains the task letter.
            # N reverses this contingency without changing any input or pulse count.
            expected = slot == (query ^ world ^ int(kind == "N")) or kind in ("P", "R")
            block.append(
                component(spec, v, letter, slot, query, kind)
                | {
                    "effect": address[letter] if expected else None,
                    "frozen": spec.get("freeze", False),
                }
            )
        rng.shuffle(block)
        lessons.extend(block)
    if len(lessons) != 48 * len(curriculum):
        raise ValueError("unequal blocks")
    if spec.get("mix"):
        rng.shuffle(lessons)
    return lessons


def build(seed, world, spec):
    setup = spec | {"turns": max(1, spec["program"].count("F"))}
    if (
        setup.get("training") != "first_cue"
        or setup.get("conditions") != ["first_cue"]
        or "rule" in setup
    ):
        raise ValueError("this study uses the visual query first")
    job = pairs(seed, world, setup)
    lessons = exercises(seed, world, spec, job["lessons"])
    job["lessons"] = lessons
    job["at"] = [0, len(lessons)]
    singles = [component(spec, *x) for x in parts(VIEWS)]
    job["probes"][-1:-1] = singles
    return job


def check_family(seed, spec, records):
    family = []
    previous = None
    for w, row in zip(BITS, records, strict=True):
        job = build(seed, w, spec)
        if row["request"] != digest(job):
            raise ValueError("different trials or teaching conditions")
        result = row["response"]
        validate(job, result)
        before, after = result["series"]
        if spec.get("freeze") and (
            before["responses"] != after["responses"]
            or any(m["absolute"] != 0 for m in after["change"])
        ):
            raise ValueError("learning in frozen arm")
        # No information about the interpretation of a question enters the image schedule.
        observed = [(q["cue"], q["frames"]) for q in job["lessons"]]
        signature = (job["probes"], observed, before)
        if previous is not None and previous != signature:
            raise ValueError("world visible in a stimulus or initial state")
        previous = signature
        family.append(after["responses"])
    if set(spec["program"]) <= set("PR") and family[0] != family[1]:
        raise ValueError("unobserved question rule changed the answer")
    return family


def capture(binary, seed, spec):
    raw = [run(binary, build(seed, w, spec)) for w in BITS]
    check_family(seed, spec, raw)
    return raw


def selective(data, seed, views):
    address = targets(seed, 0)
    answers = {}
    hits = []
    rejects = []
    for w in BITS:
        for v, i, s, q in parts(views):
            y = choice(data[w][v, i, s, q])
            if s == q ^ w:
                hits.append(y == address[i])
                outcome = hits[-1]
            else:
                rejects.append(y == -2)
                outcome = rejects[-1]
            answers[w, v, i, s, q] = outcome
    # The very same input must cause the correct action in one world and no action in the other.
    paired = {
        (v, i, s, q): answers[0, v, i, s, q] and answers[1, v, i, s, q]
        for v, i, s, q in parts(views)
    }
    return {
        "hit": mean(hits),
        "quiet": mean(rejects),
        "both": mean(paired.values()),
        "complete": mean(
            all(paired[v, i, s, q] for s, q in product(BITS, BITS))
            for v, i in product(views, range(4))
        ),
    }


def metrics(trial):
    d = trial["description"]
    spec, seed = d["spec"], d["seed"]
    answers = check_family(seed, spec, trial["records"])
    full = [dict(zip(cases(spec), a[:144], strict=True)) for a in answers]
    partial = [dict(zip(parts(VIEWS), a[144:-1], strict=True)) for a in answers]
    result = {}
    for tag, views in (("seen", TRAIN), ("new", NOVEL)):
        for name, ids in (("old", learned(seed)), ("held", split(seed))):
            result[f"first_cue-{name}-{tag}"] = performance(
                full, seed, spec, "first_cue", views, ids
            )
        result["partial-" + tag] = selective(partial, seed, views)
    return result
