"""Intervene on the refractory period, keeping every earlier motor and sensory event."""

from collections import defaultdict
from functools import cache
from itertools import product
from math import dist, exp
from statistics import mean

from .forecast import ACTUATORS, MOTOR
from .motor_return import capture, check_family, exact_sequence, probes, run
from .return_confirmation import arms
from .trials import targets

REVISION = "36854c9a7de4757ce701d7ed2634c4308b0332ef"
SEEDS = list(range(30200, 30208))
PERIODS = (32000, 1200)
TIMES = (5200, 7000, 12000, 34140, 34141, 34740, 34741, 40000)


def designs():
    plans = {}
    for swap, rule, period in product((0, 1), (0, 1), PERIODS):
        cfg = arms(swap, rule)["base"]
        cfg["response"]["refractory_us"] = period
        cfg["additional_feedback"] = list(TIMES[2:])
        plans[f"{swap}-{rule}-{period}"] = cfg
    return plans


def events(frame, outputs):
    return sorted(
        (t, outputs.index(i - ACTUATORS)) for i, t in frame["after"] if i - ACTUATORS in outputs
    )


@cache
def arrival(cell, strength):
    def position(i):
        return (i % 10 * 0.1, i // 10 % 8 * 0.1, i // 80 * 0.1)

    target = ACTUATORS + (cell - MOTOR) // 8
    return strength * exp(-dist(position(cell), position(target)) / 5)


def predicted_triggers(frame, outputs, period, strength=1.1, *, after=3300):
    # All spikes arriving at one trigger and time are integrated together. Actual
    # amplitudes depend on distance even though the contact weights are constant.
    train = defaultdict(float)
    for cell, t in frame["before"] + frame["after"]:
        pool = (cell - MOTOR) // 8
        if MOTOR <= cell < ACTUATORS and pool in outputs:
            train[t + 200, pool] += arrival(cell, strength)
    active = {}
    voltage = {}
    expected = []
    for (t, p), signal in sorted(train.items()):
        if p in active and t - active[p] < period:
            continue
        last, level = voltage.get(p, (0, 0.0))
        value = level * exp((last - t) / 4000) + signal
        voltage[p] = (t, value)
        if value >= 1.0:
            voltage[p] = (t, 0.0)
            active[p] = t
            if t > after:
                expected.append((t, outputs.index(p)))
    return sorted(expected)


def profile(row, baseline=None):
    d = row["description"]
    spec = d["spec"]
    outputs = targets(d["seed"], 0)[2:]
    period = spec["response"]["refractory_us"]
    tests = check_family(d["seed"], spec, row["records"])
    indexes = {q: i * 24 for i, q in enumerate(probes(spec))}
    if set(indexes) != {(None, False), *product(TIMES, (False, True))}:
        raise ValueError("unexpected test schedule")
    for frames in tests:
        for f in frames:
            if predicted_triggers(f, outputs, period) != events(f, outputs):
                raise ValueError("trigger train does not follow motor events and refractory period")
    out = {}
    for name, start in (("seen", 0), ("new", 12)):
        successes = []
        for i in range(start, start + 12):
            action = (i // 2) % 2 ^ spec["swap"]
            goals = [action ^ i % 2 ^ w ^ spec["response"]["rule"] for w in range(2)]
            passed = all(
                t[i]["action"] == action and exact_sequence(t[i:120:24], outputs, g)
                for t, g in zip(tests, goals, strict=True)
            )
            # Select on the original 32 ms graph only. Keep cases even if the
            # short period changes one of the first five test trajectories.
            if not (passed if baseline is None else i in dict(baseline[name])):
                continue
            flags = {"original_sequence": passed}
            for t in TIMES:
                for flip in (False, True):
                    for j, (world, goal) in enumerate(zip(tests, goals, strict=True)):
                        f = world[i + indexes[t, flip]]
                        in_window = [v for ts, v in events(f, outputs) if t <= ts <= t + 2500]
                        hit = in_window == [goal ^ int(flip)]
                        key = f"{t}-" + ("switch" if flip else "repeat")
                        flags[key] = flags.get(key, True) and hit
                        flags[key + "-either"] = flags.get(key + "-either", False) or hit
                        if not flip:
                            first = events(world[i], outputs)[0][0]
                            flags[f"{t}-at-cutoff-{j}"] = t + 1500 - first == period
                            flags[f"{t}-just-before-{j}"] = t + 1500 - first == period - 1
            successes.append([i, flags])
        out[name] = successes
    return out


def same_upstream(left, right, outputs):
    blocked = {ACTUATORS + i for i in outputs}
    for l, r in zip(left["records"], right["records"], strict=True):
        a, b = l["response"], r["response"]
        one, two = a["forecast"], b["forecast"]
        if (
            a["series"] != b["series"]
            or one["reply"] != two["reply"]
            or one["exposure"] != two["exposure"]
        ):
            raise ValueError("changed training history")
        for u, v in zip(one["batches"][0]["tests"], two["batches"][0]["tests"], strict=True):
            if u["before"] != v["before"] or [x for x in u["after"] if x[0] not in blocked] != [
                x for x in v["after"] if x[0] not in blocked
            ]:
                raise ValueError("trigger intervention affected other cells")


def report(rows):
    results = {}
    refs = {}
    for row in rows:
        meta = row["description"]
        n, key = meta["seed"], meta["name"]
        prefix, period = key.rsplit("-", 1)
        if period == "32000":
            p = profile(row)
            refs[n, prefix] = row, p
        else:
            other, prior = refs[n, prefix]
            same_upstream(row, other, targets(n, 0)[2:])
            p = profile(row, prior)
        results.setdefault(str(n), {})[key] = p
    means = {}
    for period in PERIODS:
        by_time = {}
        for stage in ("seen", "new"):
            flags = [
                x
                for start in results.values()
                for k, v in start.items()
                if k.endswith("-" + str(period))
                for _, x in v[stage]
            ]
            if not flags:
                raise ValueError("no early successes available")
            by_time[stage] = {
                "n": len(flags),
                "original_sequence": sum(v["original_sequence"] for v in flags),
                **{
                    f"{t}-{k}": mean(r[f"{t}-{k}"] for r in flags)
                    for t, k in product(TIMES, ("switch", "repeat", "repeat-either"))
                },
            }
        means[str(period)] = by_time
    return {"starts": results, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check_family)
