"""Exploratory reach and reuse at fixed action counts, after the primary readout."""

from collections import Counter

from neural_scaling.fit_models import crossed, interval

from .endpoints import CHANNELS, TICKS, actions, matched
from .study import check

STEPS = (7, 14, 28, 56)


def expected(k):
    """Expected occupied bins in k independent uniform draws from seven bins."""
    return CHANNELS * (1 - ((CHANNELS - 1) / CHANNELS) ** k)


def cover(act):
    seen = set()
    for i, a in enumerate(act, 1):
        seen.add(a)
        if len(seen) == CHANNELS:
            return i
    return None


def exposure(r, key, trials, tables):
    # The final command has not yet been observed by the sensor at a checkpoint.
    commands = [a for w in r["windows"] for a in w["actions"]]
    effects = [b for w in r["windows"] for b in w["effects"]]
    issued = [-1, *commands[:-1]]
    seen = set()
    outcomes = set()
    learned = set()
    previous = None
    for p, q in zip(r["probes"][:-1], r["probes"][1:], strict=True):
        known = {i for i in range(CHANNELS) if trials[p["sec"], i]["motor"]}
        fresh = reuse = other = repeat = new_outcomes = 0
        count = Counter()
        for tick in range(p["sec"] * TICKS, q["sec"] * TICKS):
            a = issued[tick]
            if a < 0:
                continue
            b = effects[tick]
            new_outcomes += int(b not in outcomes)
            outcomes.add(b)
            if a not in seen:
                fresh += 1
                seen.add(a)
            elif a in known and a in learned:
                reuse += 1
            else:
                other += 1
            repeat += int(a == previous)
            previous = a
            count[a] += 1
        check(count.total() == fresh + reuse + other, "action partition")
        learned.update(
            i for i in seen if trials[q["sec"], i]["motor"] and not trials[0, i]["motor"]
        )
        tables["quarters.csv"].append(
            dict(
                key,
                until_s=q["sec"],
                completed=count.total(),
                novel_actions=fresh,
                known_repeats=reuse,
                other_repeats=other,
                immediate_repeats=repeat,
                new_effects=new_outcomes,
                distinct=len(count),
                seen=len(seen),
                effects_ever=len(outcomes),
                **{f"action{i}": count[i] for i in range(CHANNELS)},
            )
        )


def by_stage(stage, records, tables):
    trials = {}
    for row in tables["trials.csv.gz"]:
        if row["series"] != stage:
            continue
        name = f"{row['seed']}-{row['family']}-{row['arm']}"
        trials.setdefault(name, {})[row["sec"], row["channel"]] = row
    reaches = []
    halves = []
    for name, r in records.items():
        key = {"series": stage, "seed": r["seed"], "family": r["family"], "arm": r["arm"]}
        exposure(r, key, trials[name], tables)
        control = f"{r['seed']}-{r['family']}-frozen"
        if r["arm"] != "joint" or control not in records:
            continue
        b = records[control]
        a_seq = actions(r["windows"])
        b_seq = actions(b["windows"])
        size = min(len(a_seq), len(b_seq))
        x, y = a_seq[:size], b_seq[:size]
        first = cover(x)
        other = cover(y)
        reach = dict(
            key,
            prefix=size,
            full_at=first,
            frozen_full_at=other,
            # Capped at the prefix + 1 if seven channels were never reached.
            capped_first=first or size + 1,
            capped_frozen=other or size + 1,
            distinct=len(set(x)),
            frozen_distinct=len(set(y)),
        )
        for k in STEPS:
            z = min(k, size)
            reach.update(
                {
                    f"actions{k}": z,
                    f"joint{k}": len(set(x[:z])),
                    f"frozen{k}": len(set(y[:z])),
                    f"iid{k}": expected(z),
                }
            )
        reaches.append(reach)
        half = r["seconds"] // 2
        duration = []
        for i in [0, 1]:
            aa = actions(r["windows"][i * half : (i + 1) * half])
            bb = actions(b["windows"][i * half : (i + 1) * half])
            m = matched(aa, bb)
            raw = [
                (v, w)
                for p, q in zip(
                    r["windows"][i * half : (i + 1) * half],
                    b["windows"][i * half : (i + 1) * half],
                    strict=True,
                )
                for v, w in zip(p["actions"], q["actions"], strict=True)
            ]
            duration.append(
                dict(
                    key,
                    half=i + 1,
                    different_commands=sum(v != w for v, w in raw),
                    ticks=len(raw),
                    **m,
                )
            )
        halves.extend(duration)
    if not reaches:
        return
    tables["reach.csv"].extend(reaches)
    tables["halves.csv"].extend(halves)

    def estimate(metric, control, rows, a, b):
        x = crossed(rows, lambda row: row[a])
        y = crossed(rows, lambda row: row[b])
        d, lo, hi = interval(x - y)
        tables["exploration.csv"].append(
            {
                "series": stage,
                "metric": metric,
                "control": control,
                "pairs": x.size,
                "joint": x.mean(),
                "reference": y.mean(),
                "difference": d,
                "low": lo,
                "high": hi,
            }
        )

    for k in STEPS:
        for control in ("frozen", "iid"):
            estimate(f"distinct_{k}", control, reaches, f"joint{k}", f"{control}{k}")
    estimate("first_complete_capped", "frozen", reaches, "capped_first", "capped_frozen")
    for h in (1, 2):
        subset = [r for r in halves if r["half"] == h]
        for metric, ref in (
            ("diversity", "frozen_diversity"),
            ("types", "frozen_types"),
            ("prefix_distinct", "prefix_frozen_distinct"),
        ):
            estimate(metric + f"_half{h}", "frozen", subset, metric, ref)
