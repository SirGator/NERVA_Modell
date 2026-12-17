"""Offline-only checks and measurements for the motor packet intervention."""

from collections import Counter
from statistics import mean, median

from baby0.vm import require
from baby1_native.study import readout
from neural_scaling.fit_models import crossed, interval

ARMS = ("baseline", "quarter", "spread", "both")
PROBES = (1, 25, 49, 73, 96)
MOTOR, COMPETITORS = 1504, 1532


def check_packets(probe, step, delays):
    require(set(probe["arms"]) == set(ARMS), "missing arm")
    require(type(probe["checkpoint"]) is int, "missing common state")
    spread = dict(delays)
    require(len(spread) == len(delays) and all(80 <= d <= 800 for d in spread.values()),
            "invalid projection")
    control = probe["arms"]["baseline"]
    before = control["reply"]["hashes"][:5]
    for arm in ARMS:
        trial = probe["arms"][arm]
        reply = trial["reply"]
        require(reply["hashes"][:5] == before, "upstream signals changed")
        require([reply[k] for k in ("cells", "edges", "step", "changes", "mode")] ==
                [1539, 26852, step, 0, "frozen"], "fork mismatch")
        require(reply["action"] == readout(reply), "motor mismatch")
        expected = Counter()
        for t, edge, src, dst, amp, _ in control["packets"]:
            if src >= COMPETITORS:
                continue
            if amp > 0:
                require(edge in spread, "positive packet outside projection")
                if arm in {"quarter", "both"}:
                    amp *= 0.25
                if arm in {"spread", "both"}:
                    t += spread[edge] - 440
            expected[t, edge, src, dst, amp] += 1
        observed = Counter()
        for t, edge, src, dst, amp, open_ in trial["packets"]:
            require(0 <= t <= 24000 and MOTOR <= dst < COMPETITORS and type(open_) is bool,
                    "invalid motor packet")
            if src < COMPETITORS:
                observed[t, edge, src, dst, amp] += 1
            else:
                require(amp < 0 and src - COMPETITORS != (dst - MOTOR) // 4, "invalid rival")
        require(observed == expected, "association packet dose or delay mismatch")


def measure(arm, trial, baseline):
    result, packets = trial["reply"], trial["packets"]
    q = sorted(t for t in result["quorum_us"] if t is not None)
    gap = q[1] - q[0] if len(q) >= 2 else None
    positive = [(a, free) for _, _, _, _, a, free in packets if a > 0]
    row = {
        "arm": arm, "action": result["action"], "changed": int(result["action"] != baseline),
        "first_us": q[0] if q else None, "second_us": q[1] if gap is not None else None,
        "gap_us": gap, "quorums": len(q), "no_quorum": int(not q), "tie": int(gap == 0),
        "wait": int(result["action"] == "wait"), "near": int(gap is not None and gap <= 390),
        "isolated": int(bool(q) and (gap is None or gap > 390)),
        "packets": len(positive), "available": sum(free for _, free in positive),
        "positive": sum(a for a, _ in positive),
        "available_positive": sum(a for a, free in positive if free),
    }
    for i, key in enumerate(("first", "second")):
        # Count each packet once per window across all motor targets.
        # Ties use identical windows, with no arbitrary winner.
        near = [(a, src, free) for t, _, src, _, a, free in packets
                if i < len(q) and 0 <= q[i] - t <= 390]
        row[f"{key}_positive"] = sum(a for a, _, _ in near if a > 0) if i < len(q) else None
        row[f"{key}_rival"] = -sum(a for a, src, _ in near if src >= COMPETITORS) if i < len(q) else None
        row[f"{key}_rival_available"] = (
            sum(src >= COMPETITORS and free for _, src, free in near) if i < len(q) else None
        )
    return row


def analyze(records, second):
    trials, groups, effects, timing = [], [], [], []
    for r in records:
        ids = {k: r[k] for k in ("seed", "family", "action_seed", "context")}
        for step, probe in zip(PROBES, r["probes"], strict=True):
            arms = probe["arms"]
            for name in ARMS:
                row = measure(name, arms[name], arms["baseline"]["reply"]["action"])
                trials.append({**ids, "step": step, "state": probe["checkpoint"], **row})
    for start in (True, False):
        block = [t for t in trials if (t["step"] == 1) == start]
        phase = "before" if start else "later"
        for name in ARMS:
            samples = [t for t in block if t["arm"] == name]
            groups.append({
                "phase": phase, "arm": name, "n": len(samples),
                **{k: sum(t[k] for t in samples)
                   for k in ("isolated", "near", "no_quorum", "tie", "wait", "quorums", "changed",
                             "packets", "available", "positive", "available_positive")},
            })
            for rank in ("first", "second"):
                reached = [t for t in samples if t[rank + "_us"] is not None]
                timing.append({
                    "phase": phase, "arm": name, "quorum": rank,
                    "present": len(reached), "total": len(samples),
                    "median_us": median(t[rank + "_us"] for t in reached) if reached else None,
                    "median_gap_us": median(t["gap_us"] for t in reached)
                    if reached and rank == "second" else None,
                    "positive": sum(t[rank + "_positive"] for t in reached),
                    "rival": sum(t[rank + "_rival"] for t in reached),
                    "rival_available": sum(t[rank + "_rival_available"] for t in reached),
                })
    # Collapse both contexts and all four later probes before resampling.
    block = [t for t in trials if t["step"] != 1]
    for contrast in ("quarter", "spread", "interaction", "both"):
        grouped = []
        for seed, source in sorted({(t["seed"], t["action_seed"]) for t in block}):
            rows = [t for t in block if (t["seed"], t["action_seed"]) == (seed, source)]
            require(len(rows) == 2 * 4 * len(ARMS), "missing context or time point")
            pair = {"seed": seed, "family": source}
            for k in ("isolated", "wait"):
                avg = {a: mean(t[k] for t in rows if t["arm"] == a) for a in ARMS}
                pair[k] = (avg["both"] - avg["spread"] - avg["quarter"] + avg["baseline"]
                           if contrast == "interaction" else avg[contrast] - avg["baseline"])
            grouped.append(pair)
        diff = mean(p["isolated"] for p in grouped)
        wait = mean(p["wait"] for p in grouped)
        lo, hi = interval(crossed(grouped, lambda p: p["isolated"]))[1:] if second else (None, None)
        passed = diff >= 0.20 and wait <= 0.10 and lo > 0 if second and contrast == "both" else None
        effects.append({"contrast": contrast, "isolated_change": diff, "lower95": lo,
                        "upper95": hi, "wait_change": wait, "passes": passed})
    return {"probes": trials, "groups": groups, "effects": effects, "timing": timing}
