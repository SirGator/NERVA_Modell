"""Cross two self-triggered actions and two visual states under opposite physical consequences."""

import random
from itertools import product
from statistics import mean

from .survey import BASE, ring
from .trials import NOVEL, TRAIN, bank, digest, questions, run, targets, validate
from .trials import build as policy

REVISION = "37273947aa18292c3818a82dbce6837f2b790494"
BITS = (0, 1)
VIEWS = TRAIN + NOVEL
DEADLINE = 3300
MOTOR = 608
ACTUATORS = 640
STATE = 644
COPY = 772
RELAY = 788
SENSE = 916
END = 948


def scene(view, letter, context, **other):
    images = bank("still")
    return {
        "cue": images[view, "im"[letter]] if letter is not None else (),
        "context": images[view, "cx"[context]] if context is not None else (),
        "state": bool(context),
        "feedback": None,
    } | other


def panel():
    qs = [scene(*q) for q in product(VIEWS, BITS, BITS)]
    qs.extend(scene(TRAIN[0], a, None) for a in BITS)
    qs.extend(scene(TRAIN[0], None, c) for c in BITS)
    qs.append(scene(TRAIN[0], None, None))
    qs.extend(
        [
            qs[0] | {"feedback": 3800},
            qs[0] | {"feedback": 3800, "reverse": True},
            qs[0] | {"feedback": 5200},
        ]
    )
    return qs


def topology(parts=2, **options):
    return {
        "layout": ring(parts, 3 if parts > 1 else 0),
        "settings": BASE | {"rate": 0.024, "depression": 0.008},
        "forecast": {
            "actuation": 0.55,
            "vision": 0.13,
            "movement": 0.115,
            "integration": 1200.0,
            "mass": 5.2,
            "rate": 0.03,
            "depression": 0.012,
            "prime": True,
            "bundle": True,
            "copy_delay": 400,
            "context_delay": 1790,
            "test_delays": [400, 10400],
        }
        | options,
    }


def exposures(seed, spec):
    rng = random.Random(f"exposure/{seed}")
    base = list(product(TRAIN, BITS, BITS))
    schedule = [q for _ in range(spec.get("turns", 4)) for q in rng.sample(base, len(base))]
    waits = spec.get("feedback", [3800])
    if not waits or len(schedule) % len(waits):
        raise ValueError("unbalanced feedback timing")
    timing = waits * (len(schedule) // len(waits))
    random.Random(f"times/{seed}").shuffle(timing)
    lessons = [scene(*q, feedback=t) for q, t in zip(schedule, timing, strict=True)]
    if spec.get("no_context"):
        for q in lessons:
            q["context"] = ()
    if spec.get("scrambled"):
        # Invert exactly half the outcomes for each complete physical stimulus.
        if spec.get("turns", 4) % 2:
            raise ValueError("need paired outcomes")
        reverse = {}
        rng = random.Random(f"scramble/{seed}")
        for triple in base:
            reverse[triple] = [False, True] * (spec.get("turns", 4) // 2)
            rng.shuffle(reverse[triple])
        for item, idx in zip(lessons, schedule, strict=True):
            item["reverse"] = reverse[idx].pop()
    return lessons


def build(seed, world, spec):
    if world not in BITS:
        raise ValueError("unknown consequence mapping")
    job = policy(seed, spec.get("swap", 0), spec)
    job["lessons"] = job["lessons"][:36]
    job["at"] = [36]
    job["probes"] = questions("still", symbols="im")
    electrodes = list(range(32))
    random.Random(f"senses/{seed}").shuffle(electrodes)
    job["forecast"] = spec["forecast"] | {
        "outputs": targets(seed, 0)[:2],
        "senses": [electrodes[:16], electrodes[16:]],
        "invert": bool(world),
        "exposure": exposures(seed, spec),
        "probes": panel(),
    }
    return job


def action(frame, outputs):
    ids = [i - ACTUATORS for i, t in frame["before"] if ACTUATORS <= i < STATE]
    return outputs.index(ids[0]) if len(ids) == 1 and ids[0] in outputs else None


def signal(frame, senses):
    return tuple(
        sum(i - SENSE in ports for i, t in frame["before"] if SENSE <= i < END) for ports in senses
    )


def prediction(frame, senses):
    counts = signal(frame, senses)
    if max(counts) < 4:
        return -2
    if abs(counts[0] - counts[1]) < 2:
        return -1
    return int(counts[1] > counts[0])


def validate_frame(f, q, plan, delay, train, *, recovery_period=None):
    early, late = f["before"], f["after"]
    limit = END + (16 if not train and plan.get("reply", {}).get("inhibition") else 0)
    for events, lo, hi in ((early, 1, DEADLINE), (late, DEADLINE + 1, 64000)):
        if events != sorted(events) or any(
            type(a) is not int or type(t) is not int or not MOTOR <= a < limit or not lo <= t <= hi
            for a, t in events
        ):
            raise ValueError("invalid cell or spike time")
        previous = {}
        for i, t in events:
            if i in previous:
                # With delayed feedback the two response pools can fire again.
                reply = plan.get("reply")
                if train or lo == 1 or not reply or recovery_period is None:
                    raise ValueError("unexpected repeated spike")
                motor = MOTOR <= i < ACTUATORS
                pool = (i - MOTOR) // 8 if motor else i - ACTUATORS
                period = recovery_period if motor else reply.get("refractory_us", 32000)
                if pool not in reply["outputs"] or t - previous[i] < period:
                    raise ValueError("unexpected repeated reply or refractory violation")
            previous[i] = t
    if len(f["changes"]) != 2 or any(
        len(side) != 2 or any(type(n) is not int or n < 0 for n in side) for side in f["changes"]
    ):
        raise ValueError("invalid weight change")
    if (not train or plan.get("frozen")) and any(map(any, f["changes"])):
        raise ValueError("learning during a probe or frozen exposure")
    if not plan.get("learn_inputs") and any(side[0] for side in f["changes"]):
        raise ValueError("unexpected plasticity on the side path")
    active = action(f, plan["outputs"])
    effect = (
        None
        if active is None
        else active ^ int(q["state"] ^ plan["invert"] ^ q.get("reverse", False))
    )
    if (f["action"], f["lamp"]) != (active, effect):
        raise ValueError("consequence does not follow the physical trigger")
    all_events = early + late
    received = sorted(i - STATE for i, t in all_events if STATE <= i < COPY and t == 1)
    if received != sorted(q["context"]):
        raise ValueError("different state input")
    sources = {i - ACTUATORS: t for i, t in all_events if ACTUATORS <= i < STATE}
    expected = [
        (COPY + j * 8 + k, sources[p] + delay)
        for j, p in enumerate(plan["outputs"])
        if p in sources
        for k in range(8)
    ]
    if sorted((i, t) for i, t in all_events if COPY <= i < RELAY) != expected:
        raise ValueError("copy does not follow actual movement")
    primed = [i for i, t in early if i >= SENSE and t == 801]
    if primed != (list(range(SENSE, END)) if train and plan.get("prime") else []):
        raise ValueError("missing or misplaced preparation signal")
    if not q["cue"] and any(i < STATE for i, t in all_events):
        raise ValueError("spurious movement on a blank")
    return tuple((i, t) for i, t in all_events if i < SENSE)


def check_family(seed, spec, records):
    matched = None
    worlds = []
    for w, row in zip(BITS, records, strict=True):
        job = build(seed, w, spec)
        if row["request"] != digest(job):
            raise ValueError("different exposure or test input")
        reply = row["response"]
        validate(job, reply)
        f = reply["forecast"]
        if [
            f[k]
            for k in ("cells", "contacts", "before", "first_copy", "first_relay", "first_sense")
        ] != [END, 18480, DEADLINE, COPY, RELAY, SENSE]:
            raise ValueError("unknown circuit budget")
        p = job["forecast"]
        observed = [
            validate_frame(r, q, p, p["copy_delay"], True)
            for r, q in zip(f["exposure"], p["exposure"], strict=True)
        ]
        tests = {}
        for block, d in zip(f["batches"], p["test_delays"], strict=True):
            if d != block["delay"]:
                raise ValueError("unexpected delay")
            cases = block["tests"]
            observed.extend(
                validate_frame(r, q, p, d, False) for r, q in zip(cases, p["probes"], strict=True)
            )
            if (
                any(r["before"] != cases[0]["before"] for r in cases[-3:])
                or cases[28]["before"]
                or cases[28]["after"]
            ):
                raise ValueError("late feedback changed a prior response or silent blank")
            if tests:
                for a, b in zip(next(iter(tests.values())), cases, strict=True):

                    def motor(x):
                        return [(i, t) for i, t in x["before"] + x["after"] if i < STATE]

                    if motor(a) != motor(b):
                        raise ValueError("copy shift changed the actuator")
            tests[d] = cases
        same = (
            {k: v for k, v in reply.items() if k != "forecast"},
            observed,
            f["exposure"][0]["before"],
        )
        if matched is not None and matched != same:
            raise ValueError("untrained lamp mapping changed the upstream signal")
        matched = same
        worlds.append(tests)
    return worlds


def capture(binary, seed, spec):
    records = [run(binary, build(seed, w, spec)) for w in BITS]
    check_family(seed, spec, records)
    return records


def metrics(trial):
    d = trial["description"]
    seed, spec = d["seed"], d["spec"]
    worlds = check_family(seed, spec, trial["records"])
    senses = build(seed, 0, spec)["forecast"]["senses"]
    out = {}
    for delay in worlds[0]:
        batches = [t[delay] for t in worlds]
        for tag, offset in (("seen", 0), ("new", 12)):
            items = []
            for j in range(offset, offset + 12):
                pair = [batch[j] for batch in batches]
                moves = [r["action"] for r in pair]
                guess = [prediction(r, senses) for r in pair]
                performed = moves[0] is not None
                policy_ok = moves[0] == ((j // 2) % 2) ^ spec.get("swap", 0)
                hit = [g == r["lamp"] for g, r in zip(guess, pair, strict=True)]
                items.append(
                    {
                        "policy": policy_ok,
                        "performed": performed,
                        "anticipation": all(hit),
                        "both": all(hit) and policy_ok,
                        "accuracy": mean(hit),
                        "quiet": mean(v == -2 for v in guess),
                        "ambiguous": mean(v == -1 for v in guess),
                        "wrong": mean(
                            v >= 0 and not good for v, good in zip(guess, hit, strict=True)
                        ),
                        "activity": sum(RELAY <= i < SENSE for i, t in pair[0]["before"]),
                    }
                )
            group = {k: mean(r[k] for r in items) for k in items[0]}
            group["complete"] = mean(all(q["both"] for q in items[i : i + 4]) for i in (0, 4, 8))
            group["false_alarm"] = mean(
                prediction(row[i], senses) >= 0 for row in batches for i in range(24, 28)
            )
            out[f"{delay}-{tag}"] = group
    return out
