"""A visual question about position with whole unordered pairs held out of training."""

import random
from itertools import product
from statistics import mean

from .inputs import SYMBOLS, TRAIN
from .scores import choice
from .trials import NOVEL, bank, digest, run, targets, validate

REVISION = "0358f104bf86b087af62afdffef0d4919e959e03"
PAIRS = ((0, 1), (2, 3), (0, 2), (1, 3), (0, 3), (1, 2))
BITS = (0, 1)
VIEWS = TRAIN + NOVEL
QUESTIONS = ("w", "g")
PREFIX = (
    "first_cue",
    "blank_cue",
    "cue_alone",
    "cue_first_only",
    "cue_second_only",
    "earlier_cue",
    "later_cue",
    "early_first",
    "late_first",
)
PROBES = (
    "asked",
    "no_question",
    "no_first",
    "no_second",
    "question_only",
    *PREFIX,
    "short_gap",
    "long_gap",
    "early_question",
    "late_question",
)


def split(seed):
    # Every holdout is a perfect matching. Each symbol occurs equally in both positions.
    return tuple(range(2 * (seed % 3), 2 * (seed % 3) + 2))


def learned(seed):
    return tuple(i for i in range(len(PAIRS)) if i not in split(seed))


def schedule(seed, turns):
    rng = random.Random(f"position/{seed}")
    base = list(product(TRAIN, learned(seed), BITS, BITS))
    return [task for _ in range(turns) for task in rng.sample(base, len(base))]


def question(spec, view, pair, reverse, request, condition):
    if condition not in PROBES:
        raise ValueError("unrecognized question")
    eyes = bank(spec.get("source", "still"))
    query_view = view if spec.get("vary_question") else TRAIN[0]
    q = eyes[query_view, QUESTIONS[request]]
    i, j = PAIRS[pair][:: (-1 if reverse else 1)]
    a, b = eyes[view, SYMBOLS[i]], eyes[view, SYMBOLS[j]]
    d = spec["lag"]
    if condition in PREFIX:
        start = spec.get("prefix", d)
        if not 600 <= start <= 3600 or start + d > 4800:
            raise ValueError("invalid lead time")
        # Alter one interval while preserving the identities and order of all other pulses.
        start += {"earlier_cue": 200, "later_cue": -200}.get(condition, 0)
        offset = {"early_first": -200, "late_first": 200}.get(condition, 0)
        frames = []
        if condition not in ("cue_alone", "cue_second_only"):
            frames.append({"at": start + offset, "cue": a})
        if condition not in ("cue_alone", "cue_first_only"):
            frames.append({"at": start + d, "cue": b})
        return {"cue": () if condition == "blank_cue" else q, "frames": frames}
    gap = {"short_gap": d // 2, "long_gap": d * 2}.get(condition, d)
    pause = {"early_question": d // 2, "late_question": d * 2}.get(condition, d)
    if condition in ("no_first", "question_only"):
        a = ()
    if condition in ("no_second", "question_only"):
        b = ()
    frames = []
    if b:
        frames.append({"at": gap, "cue": b})
    if condition != "no_question":
        frames.append({"at": gap + pause, "cue": q})
    return {"cue": a, "frames": frames}


def desired(seed, world, spec, pair, reverse, request):
    rule = spec.get("rule", "question")
    position = {"question": request ^ world, "first": 0, "last": 1}[rule]
    return targets(seed, 0)[PAIRS[pair][position ^ reverse]]


def cases(spec):
    return product(spec.get("conditions", ["asked"]), VIEWS, range(len(PAIRS)), BITS, BITS)


def build(seed, world, spec):
    schedule_items = schedule(seed, spec.get("turns", 2))
    if world not in BITS or not schedule_items or not 600 <= spec["lag"] <= 2400:
        raise ValueError("invalid timeline")
    delay = spec["lag"] + spec.get("prefix", spec["lag"])
    settings = spec["settings"] | {
        "eye_refractory": 300,
        "interval": delay + 2600,
        "motor_refractory": delay + 4900,
    }
    lessons = [
        question(spec, v, i, r, q, spec.get("training", "asked"))
        | {"effect": desired(seed, world, spec, i, r, q), "frozen": spec.get("freeze", False)}
        for v, i, r, q in schedule_items
    ]
    panel = [question(spec, v, i, r, q, k) for k, v, i, r, q in cases(spec)]
    return {
        "seed": seed,
        "settings": settings,
        "layout": spec["layout"],
        "lessons": lessons,
        "probes": [*panel, {"cue": ()}],
        "at": [0, len(lessons)],
    }


def check_family(seed, spec, records):
    outputs = []
    for world, record in zip(BITS, records, strict=True):
        job = build(seed, world, spec)
        if record["request"] != digest(job):
            raise ValueError("unrecognized images, positions, mapping or schedule")
        data = record["response"]
        validate(job, data)
        before, after = data["series"]
        if spec.get("freeze") and (
            after["responses"] != before["responses"]
            or any(metric["absolute"] != 0 for metric in after["change"])
        ):
            raise ValueError("drift without learning")
        for stage in data["series"]:
            same = {}
            for q, r in zip(job["probes"], stage["responses"], strict=True):
                key = (q["cue"], tuple((f["at"], f["cue"]) for f in q.get("frames", [])))
                if same.setdefault(key, r) != r:
                    raise ValueError("identical visual schedules produced different responses")
        outputs.append(data["series"])
    if outputs[0][0] != outputs[1][0]:
        raise ValueError("training visible at baseline")
    if spec.get("rule", "question") != "question" and outputs[0] != outputs[1]:
        raise ValueError("a fixed position depends on the target assignment")
    return outputs


def capture(binary, seed, spec):
    rows = [run(binary, build(seed, world, spec)) for world in BITS]
    check_family(seed, spec, rows)
    return rows


def performance(data, seed, spec, condition, views, pairs):
    hit = {}
    winners = {}
    counts = []
    slot = []
    other = []
    strangers = []
    margins = []
    ports = targets(seed, 0)
    for w, v, i, r, q in product(BITS, views, pairs, BITS, BITS):
        key = w, v, i, r, q
        response = data[w][condition, v, i, r, q]
        winner = choice(response)
        expected = desired(seed, w, spec, i, r, q)
        winners[key] = winner
        hit[key] = winner == expected
        slot.append(PAIRS[i][r] == ports.index(expected))
        contained = [ports[c] for c in PAIRS[i]]
        other.append(winner in contained and winner != expected)
        strangers.append(winner >= 0 and winner not in contained)
        votes = [sum(t != 0 for t in response["motor"][p : p + 8]) for p in (0, 8, 16, 24)]
        counts.append(sum(votes))
        margins.append(votes[expected] - max(n for j, n in enumerate(votes) if j != expected))
    full = {
        (w, v, i): all(hit[w, v, i, r, q] for r, q in product(BITS, BITS))
        for w, v, i in product(BITS, views, pairs)
    }
    return {
        "items": mean(hit.values()),
        "first": mean(h for h, k in zip(hit.values(), slot, strict=True) if k)
        if any(slot)
        else None,
        "last": mean(h for h, k in zip(hit.values(), slot, strict=True) if not k)
        if not all(slot)
        else None,
        "both_queries": mean(
            hit[w, v, i, r, 0] and hit[w, v, i, r, 1]
            for w, v, i, r in product(BITS, views, pairs, BITS)
        ),
        "unchanged": mean(
            winners[w, v, i, r, 0] >= 0 and winners[w, v, i, r, 0] == winners[w, v, i, r, 1]
            for w, v, i, r in product(BITS, views, pairs, BITS)
        ),
        "full": mean(full.values()),
        "reassigned": mean(full[0, v, i] and full[1, v, i] for v, i in product(views, pairs)),
        "switch": mean(
            hit[0, v, i, r, q] and hit[1, v, i, r, q]
            for v, i, r, q in product(views, pairs, BITS, BITS)
        ),
        "silent": mean(y == -2 for y in winners.values()),
        "tie": mean(y == -1 for y in winners.values()),
        "other": mean(other),
        "stranger": mean(strangers),
        "motor": mean(counts),
        "margin": mean(margins),
    }


def metrics(row):
    d = row["description"]
    spec = d["spec"]
    seed = d["seed"]
    answers = check_family(seed, spec, row["records"])
    data = [dict(zip(cases(spec), r[-1]["responses"][:-1], strict=True)) for r in answers]
    result = {}
    for k in spec.get("conditions", ["asked"]):
        for tag, views in [("seen", TRAIN), ("new", NOVEL)]:
            for label, pairs in [("old", learned(seed)), ("held", split(seed))]:
                values = performance(data, seed, spec, k, views, pairs)
                if spec.get("rule", "question") == "question" and (
                    (
                        k in ("no_question", "question_only", "blank_cue", "cue_alone")
                        and values["full"]
                    )
                    or (spec.get("freeze") and values["switch"])
                ):
                    raise ValueError("solved an unobservable position")
                result[f"{k}-{label}-{tag}"] = values
    return result
