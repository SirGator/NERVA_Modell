"""Train delayed inhibition of expected repetitions after output recovery."""

from statistics import mean

from .forecast_search import run
from .formation import validate as validate_growth
from .motor_return import capture, check_family, variant
from .trials import digest, targets
from .trigger_period import events, predicted_triggers

REVISION = "1688932936445b78dd61593222e4bc0860ee6d8a"
SEEDS = list(range(30300, 30308))


def design(*, mode="bundle", swap=0, rule=0, times=(12000, 14000, 16000), **gate):
    spec = variant(mode, swap=swap, rule=rule)
    spec["response"].update(
        refractory_us=1200, inhibition={"threshold": 0.9, "delay": 8500, "weight": 4.0} | gate
    )
    spec["test_times"] = list(times)
    return spec


def designs():
    return {
        "local": design(),
        "frozen": design(frozen=True),
        "cross": design(cross=True),
        "cut": design(weight=0.0),
        "retained": design(keep_collateral=True),
        "feedback": design(frozen=True, keep_collateral=True),
        "loose": design(threshold=0.6),
        "strict": design(threshold=1.1),
        "weak": design(weight=2.0),
        "fast": design(delay=6500),
        "slow": design(delay=10500),
        "mixed": design(mode="scrambled"),
        "one": design(mode="one"),
        "four": design(mode="four"),
        "opposite": design(swap=1, rule=1),
    }


def assess(frames, ports, target, expected, times):
    if len(frames) != 1 + 2 * len(times):
        raise ValueError("invalid test sequence")
    a = frames[0]
    policy = a["action"] == target
    first = events(a, ports)
    early = policy and len(first) == 1 and first[0][1] == expected and first[0][0] < 5200
    results = {"policy": policy, "early": early}
    for i, t in enumerate(times):
        regular = events(frames[1 + 2 * i], ports)
        unusual = events(frames[2 + 2 * i], ports)
        same = early and regular == first
        change = (
            early
            and len(unusual) == 2
            and unusual[0] == first[0]
            and unusual[1][1] == 1 - expected
            and t <= unusual[1][0] <= t + 2500
        )
        results.update({f"{t}-quiet": same, f"{t}-switch": change, f"{t}-exact": same and change})
    results["sequence"] = all(results[f"{t}-exact"] for t in times)
    return results


def measure(row):
    d = row["description"]
    spec = d["spec"]
    tests = check_family(d["seed"], spec, row["records"])
    times = spec["test_times"]
    if not times or sorted(set(times)) != times or times[0] < 10000:
        raise ValueError("test before motor recovery")
    ports = targets(d["seed"], 0)[2:]
    for batch in tests:
        for f in batch:
            if predicted_triggers(f, ports, spec["response"]["refractory_us"]) != events(f, ports):
                raise ValueError("incorrect motor response")
    scores = {}
    for view, begin in (("seen", 0), ("new", 12)):
        flags = []
        for i in range(begin, begin + 12):
            target = spec["swap"] ^ (i // 2 % 2)
            worlds = [
                assess(
                    batch[i:-5:24],
                    ports,
                    target,
                    target ^ i % 2 ^ w ^ spec["response"]["rule"],
                    times,
                )
                for w, batch in enumerate(tests)
            ]
            flags.append({k: all(y[k] for y in worlds) for k in worlds[0]})
        rates = {k: mean(x[k] for x in flags) for k in flags[0]}
        for k in ("early", "sequence"):
            rates[k + "_all"] = mean(all(x[k] for x in flags[j : j + 4]) for j in range(0, 12, 4))
        rates["false_alarm"] = mean(bool(events(f, ports)) for batch in tests for f in batch[-5:-1])
        scores[view] = rates
    return scores


def describe(rows):
    results = {}
    refs = {}
    for row in rows:
        meta = row["description"]
        spec, seed = meta["spec"], meta["seed"]
        for world, record in enumerate(row["records"]):
            f = record["response"]["forecast"]
            if cfg := spec["forecast"].get("formation"):
                validate_growth(cfg, f["formation"])
                if f["formation"] != row["records"][0]["response"]["forecast"]["formation"]:
                    raise ValueError("formation differs across worlds")
            key = (
                seed,
                world,
                spec["swap"],
                spec["response"]["rule"],
                spec["layout"]["parts"],
                bool(spec.get("scrambled")),
                digest(spec["forecast"]),
            )
            prior = (
                f["exposure"],
                f["reply"]["weights"],
                [frame["before"] for frame in f["batches"][0]["tests"]],
            )
            if refs.setdefault(key, prior) != prior:
                raise ValueError(
                    "inhibitory intervention changed upstream training or initial action"
                )
        results.setdefault(str(seed), {})[meta["name"]] = measure(row)
    means = {
        k: {
            view: {f: mean(s[k][view][f] for s in results.values()) for f in v}
            for view, v in views.items()
        }
        for k, views in next(iter(results.values())).items()
    }
    return {"starts": results, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
