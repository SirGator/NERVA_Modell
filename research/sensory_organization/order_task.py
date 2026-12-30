"""Two visual onsets. Reversal preserves the union of active electrodes exactly."""

import random
from collections import Counter
from statistics import mean

from .inputs import SYMBOLS, TRAIN
from .scores import choice
from .trials import NOVEL, bank, digest, run, targets, validate

REVISION = "26a9809a2fa554f8cd3fb3ab2407f7ff58a9df17"
WORLDS = (0, 1)
DIRECTIONS = (0, 1)
VIEWS = TRAIN + NOVEL
PAIRS = [(i, (i + 1) % 4) for i in range(4)]
CONDITIONS = ("ordered", "flat", "first", "last", "faster", "slower")


def schedule(seed, turns):
    rng = random.Random(f"order/{seed}")
    row = [(v, i, d) for v in TRAIN for i in range(4) for d in DIRECTIONS]
    return [q for _ in range(turns) for q in rng.sample(row, len(row))]


def item(spec, view, index, direction, condition):
    x, y = PAIRS[index]
    if direction:
        x, y = y, x
    source = bank(spec.get("source", "still"))
    symbols = spec.get("symbols", SYMBOLS)
    first, second = (source[view, symbols[k]] for k in (x, y))
    delay = spec["delay"]
    if not 100 <= delay <= 4800 or condition not in (*CONDITIONS, "late", "sorted"):
        raise ValueError("invalid sensory timing")
    if condition == "first":
        return {"cue": first}
    if condition == "last":
        return {"cue": (), "second": second, "after": delay}
    full = spec.get("full_frames", False)
    if condition == "sorted":
        if not full:
            raise ValueError("the count-matched control requires two full frames")
        # Preserve multiset, overlap, timing and counts. Use a single deterministic
        # ordering of exclusive addresses regardless of which image came first.
        shared = set(first) & set(second)
        exclusive = sorted(set(first) ^ set(second))
        return {
            "cue": sorted([*shared, *exclusive[::2]]),
            "second": sorted([*shared, *exclusive[1::2]]),
            "after": delay,
        }
    late = second if full and condition != "flat" else sorted(set(second) - set(first))
    if condition == "late":
        return {"cue": (), "second": late, "after": delay}
    # The simultaneous control fires the union once. In the first two
    # development searches all conditions also subtract the overlap.
    lag = {"flat": 0, "ordered": delay, "faster": delay // 2, "slower": delay * 2}[condition]
    return {"cue": first, "second": late, "after": lag}


def cases(spec):
    for condition in spec.get("conditions", CONDITIONS):
        for v in VIEWS:
            for i in range(4):
                for d in DIRECTIONS:
                    yield condition, v, i, d


def single_frame_ceiling(spec, view):
    """Best possible lookup on the actual first OR late input within a view.

    The diagnostic sees the true mapping. No such table reaches a network.
    """
    panels = {k: {} for k in ("first", "late", "union", "counts")}
    for i in range(len(PAIRS)):
        for d in DIRECTIONS:
            row = item(spec, view, i, d, "ordered")
            a, b = tuple(row["cue"]), tuple(row["second"])
            for name, image in (
                ("first", a),
                ("late", b),
                ("union", tuple(sorted(set(a) | set(b)))),
                ("counts", tuple(sorted(a + b))),
            ):
                panels[name].setdefault(image, Counter())[d] += 1
    return {
        k: sum(max(counts.values()) for counts in group.values()) / (2 * len(PAIRS))
        for k, group in panels.items()
    }


def action(seed, world, spec, i, d):
    if spec.get("simple", False):
        # Positive control. Only the identity class of the first image matters.
        d = PAIRS[i][d] % 2
    return targets(seed, world)[d]


def build(seed, world, spec):
    schedule_items = schedule(seed, spec.get("turns", 3))
    if world not in WORLDS or not schedule_items:
        raise ValueError("invalid training schedule")
    delay = spec["delay"]
    settings = spec["settings"] | {"interval": delay + 2600, "motor_refractory": delay + 4900}
    if spec.get("full_frames"):
        settings.setdefault("eye_refractory", 300)
        if any(v != 0.5 for view in VIEWS for v in single_frame_ceiling(spec, view).values()):
            raise ValueError("direction visible in a single frame")
    training = spec.get("training", "flat" if spec.get("flat_lessons") else "ordered")
    lessons = [
        item(spec, v, i, d, training)
        | {"effect": action(seed, world, spec, i, d), "frozen": spec.get("freeze", False)}
        for v, i, d in schedule_items
    ]
    panel = [item(spec, v, i, d, c) for c, v, i, d in cases(spec)] + [{"cue": ()}]
    return {
        "seed": seed,
        "settings": settings,
        "layout": spec["layout"],
        "lessons": lessons,
        "probes": panel,
        "at": [0, len(lessons)],
    }


def check_family(seed, spec, records):
    twins = []
    for w, r in zip(WORLDS, records, strict=True):
        job = build(seed, w, spec)
        if r["request"] != digest(job):
            raise ValueError("altered order or targets")
        value = r["response"]
        validate(job, value)
        initial, after = value["series"]
        if spec.get("freeze") and (
            after["responses"] != initial["responses"]
            or any(c["absolute"] != 0 for c in after["change"])
        ):
            raise ValueError("drift without learning")
        twins.append(value["series"])
        for stage in value["series"]:
            pairs = dict(zip(cases(spec), stage["responses"][:-1], strict=True))
            for (condition, view, i, d), response in pairs.items():
                if condition in ("flat", "sorted") and response != pairs[condition, view, i, 1 - d]:
                    raise ValueError("direction visible in a control without order")
                if condition in ("first", "last") or (
                    condition == "late" and spec.get("full_frames")
                ):
                    same = (i + (1 if d else -1) * (1 if condition == "first" else -1)) % 4
                    if response != pairs[condition, view, same, 1 - d]:
                        raise ValueError("identical single images yielded different responses")
    if twins[0][0] != twins[1][0]:
        raise ValueError("target assignment visible at baseline")
    return twins


def capture(binary, seed, spec):
    records = [run(binary, build(seed, w, spec)) for w in WORLDS]
    check_family(seed, spec, records)
    return records


def adjacent(hit, views):
    """Two complete adjacent pairs share one image in opposite roles.

    Neither frame alone nor any function of their unordered multiset can
    pass even one such set of eight decisions.
    """
    return mean(
        all(hit[w, v, j, d] for j in (i, (i + 1) % 4) for w in WORLDS for d in DIRECTIONS)
        for v in views
        for i in range(len(PAIRS))
    )


def metrics(row):
    info = row["description"]
    spec, seed = info["spec"], info["seed"]
    twins = check_family(seed, spec, row["records"])
    times = [dict(zip(cases(spec), world[-1]["responses"][:-1], strict=True)) for world in twins]
    result = {}
    for c in spec.get("conditions", CONDITIONS):
        for k, views in [("seen", TRAIN), ("new", NOVEL)]:
            hit = {}
            responses = []
            count = []
            saturated = []
            motor = []
            for w in WORLDS:
                for v in views:
                    for i in range(4):
                        for d in DIRECTIONS:
                            reply = times[w][c, v, i, d]
                            port = choice(reply)
                            hit[w, v, i, d] = port == action(seed, w, spec, i, d)
                            responses.append(port)
                            count.append(sum(reply["spikes"]))
                            votes = [
                                sum(t != 0 for t in reply["motor"][p : p + 8])
                                for p in (0, 8, 16, 24)
                            ]
                            saturated.append(votes.count(8) >= 2)
                            motor.append(sum(votes))
            result[c + "_" + k] = {
                "items": mean(hit.values()),
                "switch": mean(
                    hit[0, v, i, d] and hit[1, v, i, d]
                    for v in views
                    for i in range(4)
                    for d in DIRECTIONS
                ),
                "reverse": mean(
                    hit[w, v, i, 0] and hit[w, v, i, 1]
                    for w in WORLDS
                    for v in views
                    for i in range(4)
                ),
                "both": mean(
                    all(hit[w, v, i, d] for w in WORLDS for d in DIRECTIONS)
                    for v in views
                    for i in range(4)
                ),
                "adjacent": adjacent(hit, views),
                "whole": mean(
                    all(hit[w, v, i, d] for w in WORLDS for d in DIRECTIONS for i in range(4))
                    for v in views
                ),
                "silent": mean(n == -2 for n in responses),
                "tie": mean(n == -1 for n in responses),
                "activity": mean(count),
                "saturated": mean(saturated),
                "motor": mean(motor),
            }
            if (
                not spec.get("simple")
                and (
                    c in ("first", "last", "sorted", "flat")
                    or (c == "late" and spec.get("full_frames"))
                )
                and result[c + "_" + k]["adjacent"]
            ):
                raise ValueError("the panel retained a hidden order cue")
    return result
