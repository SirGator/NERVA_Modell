"""First-view receptors and fixed actions. No access to test outcomes."""

from bisect import bisect_right
from math import isfinite
from statistics import fmean, pstdev
import numpy as np
from allocation.corpus import draw
from capability_lab.choice import call
from capability_lab.experiment import check
from .crossfit import coverage

MIX = (0.0, 0.5, 1.0, 2.0, None)
POLICIES = ("margin", "risk", "value")
BUDGETS = (0, 5, 10, 20, 40, 100)
GAPS = (0.025, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.65, 0.8, 1.0, 1.25, 1.5, 1.8, 2.2, 3.0)
LEVELS = (0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.25, 2.5, 3.0, 4.0)
COVER = (0.1, 0.25, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0)


def rank(v):
    check(len(v) == 60 and all(isfinite(x) for x in v), "invalid voltages")
    return sorted(range(60), key=lambda j: -v[j])


def choose(v):
    i, j = rank(v)[:2]
    return (
        i
        if np.float32(v[i]) - np.float32(v[j]) > np.float32(1e-6) * max(1.0, abs(np.float32(v[i])))
        else None
    )


def mix(a, b, weight):
    check(weight in MIX and len(a) == len(b) == 60, "invalid combination")
    if weight is None:
        return b
    return (
        np.asarray(a, dtype=np.float32) + np.float32(weight) * np.asarray(b, dtype=np.float32)
    ).tolist()


def fit_mix(early, later, y):
    results = []
    for w in MIX:
        pred = [choose(mix(a, b, w)) for a, b in zip(early, later, strict=True)]
        results.append(dict(weight=w, correct=sum(p == t for p, t in zip(pred, y, strict=True))))
    return max(results, key=lambda r: r["correct"])["weight"], results


def receptors(v, attr):
    i, j, k = rank(v)[:3]
    gap = bisect_right(GAPS, v[i] - v[j])
    word = bisect_right(COVER, attr["words"])
    length = bisect_right((2, 3, 4, 5, 7, 10, 15), attr["length"])
    return [
        "bias",
        f"gap:{gap}",
        f"next:{bisect_right(GAPS, v[j] - v[k])}",
        f"third:{bisect_right(GAPS, v[i] - v[k])}",
        f"top:{bisect_right(LEVELS, v[i])}",
        f"center:{bisect_right(LEVELS, v[i] - fmean(v))}",
        f"spread:{bisect_right((0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.7, 0.8), pstdev(v))}",
        f"word:{word}",
        f"chars:{bisect_right(COVER, attr['chars'])}",
        f"active:{bisect_right((10, 20, 30, 40, 50, 70, 90, 120, 160, 240), attr['size'])}",
        f"length:{length}",
        f"first:{i}",
        f"second:{j}",
        f"pair:{i}-{j}",
        f"local:{i}-{gap}",
        f"sparse:{word}-{gap}",
        f"long:{length}-{gap}",
    ]


def indices(groups, names):
    index = {x: i for i, x in enumerate(names)}
    check("bias" in index and len(index) == len(names), "broken receptor vocabulary")
    return [sorted(index[x] for x in row if x in index) for row in groups]


def scores(binary, gate, items, volts, vocab):
    active = [receptors(v, coverage(q.text, vocab)) for q, v in zip(items, volts, strict=True)]
    names = gate["names"]
    probes = indices(active, names)
    (r,) = call(
        binary,
        "allocate",
        [dict(op="clarify", inputs=len(names), prior=gate["state"], probes=probes)],
    )
    check(r["state"] == gate["state"] and r["before"] == [], "read changed evidence")
    result = []
    for q, v, s in zip(items, volts, r["currents"], strict=True):
        i, j = rank(v)[:2]
        result.append(
            dict(
                key=q.key,
                choice=choose(v),
                tie=draw(q.group, 13001),
                margin=v[j] - v[i],
                value=s[0],
                risk=s[1],
            )
        )
    return result


def order(rows, mode):
    check(mode in (*POLICIES, "random"), "policy")
    return sorted(
        range(len(rows)), key=lambda i: (0 if mode == "random" else -rows[i][mode], rows[i]["tie"])
    )


def threshold(rows, mode, budget=20):
    k = len(rows) * budget // 100
    check(0 < k < len(rows), "insufficient calibration rows")
    seq = order(rows, mode)
    a, b = rows[seq[k - 1]], rows[seq[k]]
    value = (a[mode] + b[mode]) * 0.5
    return dict(level=value, tie=a["tie"] if value == a[mode] else "")


def request(row, mode, limit):
    return row[mode] > limit["level"] or row[mode] == limit["level"] and row["tie"] <= limit["tie"]


def assignments(rows, limits):
    result = {}
    for mode in (*POLICIES, "random"):
        if mode != "random" and mode not in limits:
            continue
        seq = order(rows, mode)
        for pct in BUDGETS:
            result[f"{mode}-{pct}"] = sorted(seq[: len(rows) * pct // 100])
        if mode in limits:
            result[mode + "-online"] = [
                i for i, r in enumerate(rows) if request(r, mode, limits[mode])
            ]
    return result
