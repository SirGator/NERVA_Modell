"""Evaluate the trained sensory return through the two unused native motor pools."""

import random
from itertools import product
from statistics import mean

from .forecast import ACTUATORS, BITS, validate_frame
from .forecast import build as visual
from .forecast_confirmation import variants
from .forecast_search import run
from .trials import digest, targets, validate
from .trials import run as simulate

REVISION = "0a97a7b73fa6d15ad6dec3fdda381662e0044368"
SEEDS = list(range(30080, 30086))
FEEDBACK = 5200
WAIT = 7000
PROBES = ((None, False), (FEEDBACK, False), (FEEDBACK, True), (WAIT, True))


def probes(spec):
    if "test_times" in spec:
        return ((None, False),) + tuple(product(spec["test_times"], (False, True)))
    ordinary = PROBES + (((WAIT, False),) if spec.get("both_times") else ())
    return ordinary + tuple(product(spec.get("additional_feedback", ()), (False, True)))


def variant(mode="bundle", turns=4, rule=0, shift=False, swap=0, **options):
    plan = variants()[mode]
    return plan | {
        "forecast": plan["forecast"] | {"test_delays": [10400 if shift else 400]},
        "response": {"turns": turns, "rule": rule, "delay": 1300, **options},
        "swap": swap,
    }


def designs():
    return {
        "base": variant(),
        "weak": variant(turns=3),
        "strong": variant(turns=6),
        "slow": variant(delay=7600),
        "cut": variant(cut=True),
        "fixed": variant(frozen=True),
        "late_copy": variant(shift=True),
        "reversed": variant(rule=1),
        "first_reversed": variant(swap=1),
        "mixed": variant(scramble=True),
        "no_prediction": variant("frozen"),
        "mixed_exposure": variant("scrambled"),
        "no_feedback": variant("no_feedback"),
        "one": variant("one"),
        "four": variant("four"),
    }


def build(seed, w, spec):
    job = visual(seed, w, spec)
    plan = job["forecast"]
    outputs = targets(seed, 0)[2:]
    reply = spec["response"].copy()
    turns = reply.pop("turns")
    swap = reply.pop("rule")
    mixed = reply.pop("scramble", False)
    if turns < 1 or (mixed and turns % 2) or swap not in BITS:
        raise ValueError("unbalanced motor exposure")
    rng = random.Random(f"return/{seed}")
    lessons = [
        (lamp, outputs[lamp ^ swap ^ int(mixed and i % 2)])
        for i in range(turns)
        for lamp in rng.sample(BITS, 2)
    ]
    plan["reply"] = reply | {"outputs": outputs, "practice": lessons}
    qs = plan["probes"]
    plan["probes"] = [
        s | {"feedback": t, "reverse": reverse} for (t, reverse) in probes(spec) for s in qs[:24]
    ] + qs[24:29]
    return job


def trigger(frame, outputs, start, end):
    events = sorted(
        (t, outputs.index(i - ACTUATORS))
        for i, t in frame["after"]
        if start <= t < end and i - ACTUATORS in outputs
    )
    if len(events) == 0:
        return -2
    if len(events) > 1:
        return -1
    return events[0][1]


def verify_lesson(plan, state):
    command = plan["reply"]
    frozen = command.get("frozen", False)
    response = state["reply"]
    weights = response["weights"]
    if len(weights) != 512 or any(not 0 <= v <= 1 for v in weights):
        raise ValueError("invalid motor weights")
    for (lamp, target), trial in zip(command["practice"], response["trials"], strict=True):
        if sorted(i - 916 for i, t in trial["spikes"] if i >= 916 and t == 1) != sorted(
            plan["senses"][lamp]
        ):
            raise ValueError("different isolated sensory lesson")
        if frozen and trial["changes"] != 0:
            raise ValueError("updates in frozen motor path")
        if not any(i == 640 + target for i, t in trial["spikes"]):
            raise ValueError("no response activation during teaching")
    if frozen and any(abs(v - 0.001) > 1e-8 for v in weights):
        raise ValueError("different frozen strength")
    extra = command.get("inhibition")
    if extra:
        learned = response["inhibition"]
        rows = learned["weights"]
        if len(rows) != 512 or any(not 0 <= v <= 1 for v in rows):
            raise ValueError("invalid inhibitory input weights")
        motor = command["outputs"][::-1] if extra.get("cross") else command["outputs"]
        if learned["targets"] != [608 + 8 * p + j for p in motor for j in range(8)]:
            raise ValueError("misdirected inhibition")
        if extra.get("frozen") and (
            any(t["inhibitory_changes"] for t in response["trials"])
            or any(abs(v - 0.001) > 1e-8 for v in rows)
        ):
            raise ValueError("unexpected inhibitory learning")
    elif "inhibition" in response:
        raise ValueError("unexpected inhibitory region")


def check_family(seed, spec, records):
    matched = None
    data = []
    for w, row in zip(BITS, records, strict=True):
        job = build(seed, w, spec)
        if row["request"] != digest(job):
            raise ValueError("different environment or policy")
        r = row["response"]
        validate(job, r)
        x, p = r["forecast"], job["forecast"]
        extra = bool(p["reply"].get("inhibition"))
        if (
            x["cells"] != 948 + 16 * extra
            or x["contacts"] != 18992 + 544 * extra
            or x["before"] != 3300
            or len(x["batches"]) != 1
        ):
            raise ValueError("different return architecture")
        verify_lesson(p, x)
        paths = [
            validate_frame(f, q, p, p["copy_delay"], True)
            for f, q in zip(x["exposure"], p["exposure"], strict=True)
        ]
        batch = x["batches"][0]
        if batch["delay"] != p["test_delays"][0]:
            raise ValueError("different test delay")
        trials = batch["tests"]
        repeated = spec.get("additional_feedback") or spec.get("test_times")
        period = spec["settings"]["motor_refractory"] if repeated else None
        for q, f in zip(p["probes"], trials, strict=True):
            validate_frame(f, q, p, batch["delay"], False, recovery_period=period)
            paths.append(tuple((i, t) for i, t in f["before"] if i < 916))
        same = (
            {k: v for k, v in r.items() if k != "forecast"},
            paths,
            x["reply"],
            x["exposure"][0]["before"],
        )
        if matched is not None and same != matched:
            raise ValueError("consequence leaked into an earlier stage")
        matched = same
        for i in range(24):
            quiet = trials[i]
            for j, (at, _) in enumerate(probes(spec)[1:], 1):
                echo = trials[i + 24 * j]
                if quiet["before"] != echo["before"] or [
                    q for q in quiet["after"] if q[1] < at
                ] != [q for q in echo["after"] if q[1] < at]:
                    raise ValueError("actual feedback influenced a prior spike")
        if trials[-1]["before"] or trials[-1]["after"]:
            raise ValueError("unexpected response to blank")
        data.append(trials)
    return data


def capture(binary, seed, spec):
    records = [simulate(binary, build(seed, w, spec)) for w in BITS]
    check_family(seed, spec, records)
    return records


def measure(row):
    d = row["description"]
    spec = d["spec"]
    seed = d["seed"]
    test = check_family(seed, spec, row["records"])
    outputs = targets(seed, 0)[2:]
    rule = spec["response"]["rule"]
    out = {}
    for offset, view in ((0, "seen"), (12, "new")):
        values = []
        for i in range(offset, offset + 12):
            trials = []
            for w in BITS:
                omitted, regular, flip, wait = (test[w][i + 24 * j] for j in range(4))
                action = omitted["action"] == ((i // 2) % 2) ^ spec["swap"]
                expected = ((i // 2) % 2) ^ spec["swap"] ^ (i % 2) ^ w ^ rule
                response = trigger(omitted, outputs, 3301, FEEDBACK)
                late = trigger(regular, outputs, FEEDBACK, FEEDBACK + 2501)
                revised = trigger(flip, outputs, FEEDBACK, FEEDBACK + 2501)
                delayed = trigger(wait, outputs, WAIT, WAIT + 2501)
                early = action and response == expected
                stable = early and late in (-2, expected)
                correct = early and revised == 1 - expected
                strict = {}
                if spec.get("both_times"):
                    strict = {
                        "sequence": action
                        and exact_sequence(
                            [test[w][i + 24 * j] for j in range(5)], outputs, expected
                        )
                    }
                trials.append(
                    {
                        "policy": action,
                        "early": early,
                        "stable": stable,
                        "changed": correct,
                        "late": action and revised == 1 - expected,
                        "delayed": early and delayed == 1 - expected,
                        "specific": stable and correct and delayed == 1 - expected,
                        "conflict": response == -1,
                        "quiet": response == -2,
                        "mistake": response >= 0 and response != expected,
                        **strict,
                    }
                )
            values.append(
                {
                    k: mean(t[k] for t in trials)
                    if k in ("conflict", "quiet", "mistake")
                    else all(t[k] for t in trials)
                    for k in trials[0]
                }
            )
        rates = {k: mean(q[k] for q in values) for k in values[0]}
        for k in (
            ("early", "specific", "sequence") if spec.get("both_times") else ("early", "specific")
        ):
            rates[k + "_all"] = mean(all(q[k] for q in values[j : j + 4]) for j in (0, 4, 8))
        rates["false_alarm"] = mean(
            trigger(test[w][i], outputs, 3301, FEEDBACK) >= 0
            for w, i in product(BITS, range(-5, -1))
        )
        out[view] = rates
    return out


def exact_sequence(frames, outputs, expected):
    """Require the whole native response stream, including silence on the omitted branch."""
    for f, (at, reverse) in zip(frames, (*PROBES, (WAIT, False)), strict=True):
        events = sorted(
            (t, outputs.index(i - ACTUATORS)) for i, t in f["after"] if i - ACTUATORS in outputs
        )
        if len(events) != 1 + int(reverse) or events[0][1] != expected or events[0][0] >= FEEDBACK:
            return False
        if reverse and (events[1][1] != 1 - expected or not at <= events[1][0] <= at + 2500):
            return False
    return True


def describe(rows):
    starts = {}
    for row in rows:
        meta = row["description"]
        starts.setdefault(str(meta["seed"]), {})[meta["name"]] = measure(row)
    first = next(iter(starts.values()))
    means = {
        k: {
            view: {f: mean(s[k][view][f] for s in starts.values()) for f in fields}
            for view, fields in arm.items()
        }
        for k, arm in first.items()
    }
    return {"starts": starts, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
