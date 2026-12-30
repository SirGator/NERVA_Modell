"""Replay identical goal examples from four learning histories in the native graph."""

import random
from itertools import product

from .inputs import TRAIN
from .regional_survey import combination
from .timing import local
from .trials import NOVEL, WORLDS, bank, digest, run, targets, validate

REVISION = "0358f104bf86b087af62afdffef0d4919e959e03"
PAIRS = ("im", "cx", "wg", "hr")
HISTORIES = ("ab", "cb", "b", "fresh")
BRANCHES = ("repeat", "new", "other")
START = {"ab": 72, "cb": 72, "b": 36, "fresh": 0}
CHECKS = tuple(range(0, 37, 6))
PANEL = tuple(product("a", TRAIN, range(2))) + tuple(product("abd", NOVEL, range(2)))


def specifications(histories=HISTORIES, branches=BRANCHES):
    return {
        f"{order}-{h}-{k}": {"swap": order, "history": h, "branch": k}
        for order, h, k in product((0, 1), histories, branches)
    }


def roles(seed, swap):
    # Rotate four physical pairs across roles in blocks of four starts. Also run both A/B orders.
    if swap not in (0, 1):
        raise ValueError("invalid pair order")
    i = seed % 4
    pairs = list(PAIRS[i:] + PAIRS[:i])
    if swap:
        pairs[0], pairs[1] = pairs[1], pairs[0]
    return dict(zip("abcd", pairs, strict=True))


def fixed_bit(seed, swap):
    # Unrelated historical assignments cannot depend on the association to be learned next.
    return random.Random(f"background/{seed}/{swap}").randrange(2)


def stimuli(seed, role, count, phase):
    rng = random.Random(f"savings/{seed}/{phase}")
    schedule = list(product(TRAIN, range(2)))
    return [(role, view, side) for _ in range(count) for view, side in rng.sample(schedule, 6)]


def reserve(seed):
    # Only this one held-out view can appear in the new-example branch.
    return NOVEL[seed % len(NOVEL)]


def build(seed, world, spec):
    h, k, swap = spec["history"], spec["branch"], spec["swap"]
    if h not in HISTORIES or k not in BRANCHES or world not in WORLDS:
        raise ValueError("unknown history, branch or association")
    pairs = roles(seed, swap)
    setup = combination(timing="interleaved" if (seed // 4) % 2 == 0 else "inverted")
    eyes = bank("still")
    goals = targets(seed, world)
    fixed = targets(seed, fixed_bit(seed, swap))
    by_role = {
        "a": fixed[:2] if k == "other" else goals[:2],
        "b": goals[2:],
        "c": fixed[:2],
        "d": goals[:2],
    }

    def teach(role, view, side):
        return {"cue": eyes[view, pairs[role][side]], "effect": by_role[role][side]}

    timeline = []
    if h in ("ab", "cb"):
        timeline += stimuli(seed, h[0], 6, "initial")
    if h != "fresh":
        timeline += stimuli(seed, "b", 6, "interference")
    lessons = [teach(*p) for p in timeline]
    n = len(lessons)
    if n != START[h]:
        raise ValueError("incorrect pretraining duration")
    for role, view, side in stimuli(seed, "d" if k == "other" else "a", 6, "refresher"):
        lessons.append(teach(role, reserve(seed) if k == "new" else view, side))
    lessons.extend(teach(*p) for p in stimuli(seed, "b", 2, "followup"))
    at = {0, n + 48, *(n + i for i in CHECKS)}
    if n == 72:
        at.add(36)
        if spec.get("persistence"):
            at.update([30, 66])
    return {
        "seed": seed,
        "layout": setup["layout"],
        "settings": setup["settings"],
        "lessons": lessons,
        "probes": [{"cue": eyes[v, pairs[role][j]]} for role, v, j in PANEL] + [{"cue": ()}],
        "at": sorted(at),
        **(
            {"intervention": {"practice": False, "contacts": local(), "at": [72]}}
            if h == "ab"
            else {}
        ),
    }


def check_family(seed, spec, records):
    h, k = spec["history"], spec["branch"]
    data = {}
    for w, record in zip(WORLDS, records, strict=True):
        job = build(seed, w, spec)
        if record["request"] != digest(job):
            raise ValueError("changed pretraining or refresher")
        validate(job, record["response"])
        data[w] = {m["step"]: m for m in record["response"]["series"]}
    n = START[h]
    for w in WORLDS:
        if (
            data[w][0] != data[0][0]
            or n == 72
            and any(stage != data[w ^ 2][j] for j, stage in data[w].items() if j <= 36)
        ):
            raise ValueError("future assignment changed an earlier response")
        if (h != "ab" or k == "other") and data[w][n] != data[w ^ 1][n]:
            raise ValueError("the new goal is detectable before the first lesson")
    return data


def capture(binary, seed, spec):
    records = [run(binary, build(seed, w, spec)) for w in WORLDS]
    check_family(seed, spec, records)
    return records


def aligned(start):
    """Match the actual pre-refresher states, not just intended experimental conditions."""
    reference = {}
    prefix = {}
    initial = {}
    for trial in start:
        desc = trial["description"]
        spec, seed = desc["spec"], desc["seed"]
        swap, h, k = spec["swap"], spec["history"], spec["branch"]
        n = START[h]
        maps = check_family(seed, spec, trial["records"])
        for w, stages in maps.items():
            job = build(seed, w, spec)
            # A and B exchange positions between panels. Match identical inputs by address.
            for probe, answer in zip(job["probes"], stages[0]["responses"], strict=True):
                if initial.setdefault((seed, probe["cue"]), answer) != answer:
                    raise ValueError("the same initial image produced different responses")
            for step in (j for j in stages if j <= n):
                # D starts where the A history for one fixed A assignment ended.
                actual = w if k != "other" else (w & 2) + fixed_bit(seed, swap)
                key = (seed, swap, h, actual, step) if step else (seed, swap)
                if reference.setdefault(key, stages[step]) != stages[step]:
                    raise ValueError("different pre-refresher states")
            tail = job["lessons"][n:]
            if prefix.setdefault((seed, swap, k, w), tail) != tail:
                raise ValueError("different refresher or follow-up")
        yield (swap, h, k, maps)
