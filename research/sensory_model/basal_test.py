"""Learn a two-way choice and test it with a weakened target, a distractor, or neither."""

import random
from collections import Counter
from itertools import permutations, product
from statistics import mean

from sensory_organization import temporal
from sensory_organization.competition_confirmation import chosen
from sensory_organization.inputs import SYMBOLS
from sensory_organization.position import BITS, QUESTIONS
from sensory_organization.trials import NOVEL, bank, digest, targets

from .cohort import batches, run

REVISION = "a410e7c6782e862c8a86d72a633a25b7e4793749"
SEEDS = list(range(32400, 32424))
TIMES = (2400, 3600)
CONDITIONS = ("single", "empty", "double", "weak_target", "weak_other")
TRIALS = dict(zip(CONDITIONS, (48, 48, 144, 144, 144), strict=True))


def designs():
    return {
        "opposite": chosen(),
        "zero": chosen(inhibition=0.0),
        "tuned": chosen(inhibition=0.0, threshold=1.12),
        "same": chosen(opposite=False),
        "no_gate": chosen(learn_gate=False),
        "no_motor": chosen(learn_response=False),
    }


def stimuli(seed):
    """The graph sees only cue addresses and ordered frames, never the answer or the world."""
    eye = bank("still")
    weak = {}
    for v, l in product(NOVEL, SYMBOLS):
        rng = random.Random(f"basal-mask/{seed}/{v}/{l}")
        weak[v, l] = tuple(sorted(rng.sample(eye[v, l], 18)))
    for v, q in product(NOVEL, BITS):
        question = eye[v, QUESTIONS[q]]
        for j, position in product(range(4), BITS):
            pair = (j, None) if position == 0 else (None, j)
            frames = [{"at": TIMES[position], "cue": eye[v, SYMBOLS[j]]}]
            yield (q, pair, None), {"cue": question, "frames": frames}
        for pair in permutations(range(4), 2):
            for thin in (None, 0, 1):
                frames = [
                    {"at": TIMES[i], "cue": (weak if i == thin else eye)[v, SYMBOLS[j]]}
                    for i, j in enumerate(pair)
                ]
                yield (q, pair, thin), {"cue": question, "frames": frames}


def build(seed, world, spec):
    job = temporal.build(seed, world, spec)
    return job | {"probes": [p for _, p in stimuli(seed)] + [{"cue": ()}]}


def check_family(seed, spec, records):
    histories = []
    for world, record in zip(BITS, records, strict=True):
        job = build(seed, world, spec)
        if (
            record["request"] != digest(job)
            or len(job["lessons"]) != 96
            or len(job["probes"]) != 265
        ):
            raise ValueError("unmatched assignment or stimulus")
        temporal.inspect(job, record["response"])
        histories.append([(l["cue"], l["frames"]) for l in job["lessons"]])
    if histories[0] != histories[1]:
        raise ValueError("question meaning leaked through the input")


def capture(binary, seed, spec):
    records = [temporal.simulate(binary, build(seed, world, spec)) for world in BITS]
    check_family(seed, spec, records)
    return records


def task(seed, world, meta, probe):
    """Only the observer converts a question into a target or silence."""
    q, pair, thin = meta
    side = world ^ q
    address = targets(seed, 0)
    if pair[side] is None:
        return "empty", None, address[pair[side ^ 1]], 0
    rival = pair[side ^ 1]
    if rival is None:
        condition = "single"
    elif thin is None:
        condition = "double"
    else:
        condition = "weak_target" if side == thin else "weak_other"
    target = next(f["cue"] for f in probe["frames"] if f["at"] == TIMES[side])
    return (
        condition,
        address[pair[side]],
        None if rival is None else address[rival],
        temporal.mask(target),
    )


def score(bits, target, rival, requested):
    """One disjoint motor category per trial. Silence is only correct for an empty slot."""
    winner = temporal.choose(bits)
    coded = temporal.readout(bits, {})
    return {
        "trials": 1,
        "correct": int(winner == (-2 if target is None else target)),
        "hit": int(winner == target),
        "wrong": int(winner >= 0 and winner != target),
        "silent": int(winner == -2),
        "tie": int(winner == -1),
        "rival": int(winner == rival),
        "exact": int(coded == requested),
        "extra": int(bool(coded & ~requested)),
    }


def assess(seed, raw):
    totals = {k: Counter() for k in CONDITIONS}
    for world, record in zip(BITS, raw, strict=True):
        tests = record["response"]["tests"]
        for (meta, probe), trial in zip(stimuli(seed), tests[:-1], strict=True):
            group, target, rival, requested = task(seed, world, meta, probe)
            bits, _ = temporal.trace(trial)
            totals[group].update(score(bits, target, rival, requested))
    for k, t in totals.items():
        if (
            t["trials"] != TRIALS[k]
            or sum(t[m] for m in ("hit", "wrong", "silent", "tie")) != TRIALS[k]
            or t["rival"] > t["wrong"]
        ):
            raise ValueError("unmatched response categories")
    return totals


def paired(starts, other, condition, bootstrap=False):
    diffs = [
        v["opposite"][condition]["correct"] - v[other][condition]["correct"]
        for v in starts.values()
    ]
    n = TRIALS[condition]
    out = {
        "difference_pp": 100 * mean(diffs) / n,
        "counts": diffs,
        "wins_ties_losses": [sum((v > 0) - (v < 0) == s for v in diffs) for s in (1, 0, -1)],
    }
    if bootstrap:
        # Keep each start's two worlds and all of its repeated images together.
        rng = random.Random(32400)
        draws = sorted(sum(rng.choices(diffs, k=len(diffs))) for _ in range(20_000))
        out["interval_pp"] = [100 * draws[i] / (n * len(diffs)) for i in (500, -501)]
    return out


def describe(rows):
    starts = {}
    totals = {name: {k: Counter() for k in CONDITIONS} for name in designs()}
    changes = {name: Counter() for name in designs()}
    for seed, (actual, panel) in zip(SEEDS, batches(rows), strict=True):
        if seed != actual:
            raise ValueError("missing start or changed order")
        values = {}
        baseline = panel[0]["records"]
        for name, row in zip(designs(), panel, strict=True):
            if name != row["description"]["name"]:
                raise ValueError("misassigned arm")
            data = row["records"]
            values[name] = assess(seed, data)
            for condition, t in values[name].items():
                totals[name][condition].update(t)
            for a, b in zip(baseline, data, strict=True):
                x, y = a["response"], b["response"]
                changes[name]["worlds"] += 1
                changes[name]["training"] += x["training"] != y["training"]
                for i, key in enumerate(("gate", "motor")):
                    changes[name][key] += x["weights"][i] != y["weights"][i]
        starts[str(seed)] = values
    differences = {
        k: {
            cond: paired(starts, k, cond, k == "zero" and cond == "weak_target")
            for cond in CONDITIONS
        }
        for k in designs()
        if k != "opposite"
    }
    return {
        "starts": starts,
        "means": totals,
        "learning_differences": changes,
        "comparisons": differences,
    }


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
