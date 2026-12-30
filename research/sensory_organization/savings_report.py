"""Confirm learning savings conditional on a loss, retaining censored trials and entire starts."""

import json
from argparse import ArgumentParser
from itertools import pairwise, product
from pathlib import Path
from statistics import mean

import numpy as np

from .estimates import estimate, weights
from .relearning import CHECKS, HISTORIES, NOVEL, PANEL, reserve, roles
from .savings import HORIZON, wait
from .savings_confirmation import SEEDS
from .trials import read, write


def lost(r, *, stable=True):
    s = r["status"]
    return (
        s["acquired"] == 2
        and s["after"] < 2
        and (not stable or (s["prior"] == 2 and s["pre_loss"] < 2))
    )


def bounded(arm):
    return arm["wait"] if arm["wait"] is not None else HORIZON


def check(samples, seeds):
    if set(samples) != set(map(str, seeds)):
        raise ValueError("unexpected starts")
    for s in seeds:
        ids = set()
        expected = set(product((0, 1), PANEL, (0, 1)))
        for r in samples[str(s)]:
            v, role, start, slot = r["view"], r["role"], r["swap"], r["side"]
            key = start, (role, v, slot), r["background"]
            if (
                key in ids
                or key not in expected
                or r["cue"] != roles(s, start)[role][slot]
                or r["novel"] != (v in NOVEL)
                or r["reserved"] != (v == reserve(s))
            ):
                raise ValueError("unmatched case")
            ids.add(key)
            status = r["status"]
            required = {
                "a": {"acquired", "after", "prior", "pre_loss", "aid"},
                "b": {"after"},
                "d": set(),
            }
            if set(status) != required[role] or any(t not in (0, 1, 2) for t in status.values()):
                raise ValueError("incomplete acquisition record")
            if set(r["arms"]) != (
                {"repeat", "new"}
                if role == "a"
                else {"other"}
                if role == "d"
                else {"repeat", "new", "other"}
            ):
                raise ValueError("branch mismatch")
            for family in r["arms"].values():
                if set(family) != set(HISTORIES):
                    raise ValueError("history mismatch")
                for name, arm in family.items():
                    if arm["wait"] != wait(arm["counts"]) or arm["follow"] not in (0, 1, 2):
                        raise ValueError("inconsistent time to stable switches")
                    if role == "a" and name == "ab" and arm["counts"][0] != status["after"]:
                        raise ValueError("after B differs from start of refresher")
        if ids != expected:
            raise ValueError("incomplete set of cases")


def contrast(totals, ns, coverage=0.95):
    if (
        not 0 < coverage < 1
        or len(totals) != len(ns)
        or any(n < 0 or abs(delta) > HORIZON * n for delta, n in zip(totals, ns, strict=True))
    ):
        raise ValueError("invalid bounded data")
    info = {"n": sum(ns), "contributing": sum(n > 0 for n in ns), "coverage": coverage}
    if not sum(ns):
        return info | {"mean": None, "interval": None, "empty": 99999, "decision": "unresolved"}
    a = weights(len(ns))
    denom = a @ ns
    nonempty = denom > 0
    values = (a @ totals)[nonempty] / denom[nonempty]
    tail = (1 - coverage) * 0.5
    lo, hi = np.quantile(values, [tail, 1 - tail]).tolist()
    decision = "unresolved"
    if info["contributing"] >= 8:
        if lo > 0:
            decision = "faster"
        elif hi < 0:
            decision = "slower"
    return info | {
        "mean": sum(totals) / sum(ns),
        "interval": [lo, hi],
        "empty": int((~nonempty).sum()),
        "decision": decision,
    }


def history(arms):
    if not arms:
        return None
    curve = [sum(r["counts"][i] == 2 for r in arms) for i in range(len(CHECKS))]
    reached = sum(r["wait"] is not None for r in arms)
    follow = sum(r["follow"] == 2 for r in arms)
    n = len(arms)
    return {
        "n": n,
        "reached": reached,
        "censored": n - reached,
        "curve": curve,
        "mean": mean(bounded(a) for a in arms),
        "follow": follow,
        "retained": sum(a["counts"][-1] == a["follow"] == 2 for a in arms),
        "reached_follow": sum(a["wait"] is not None and a["follow"] == 2 for a in arms),
        "area": sum(x + y for x, y in pairwise(curve)) / (2 * n * (len(curve) - 1)),
        "initial_single": sum(a["counts"][0] == 1 for a in arms),
    }


def describe(cohort, branch, primary=False):
    selected = [[r["arms"][branch] for r in rows] for rows in cohort]
    counts = [len(rows) for rows in selected]
    results = {h: history([r[h] for rows in selected for r in rows]) for h in HISTORIES}
    savings = {}
    for control in ("fresh", "cb", "b"):
        totals = [sum(bounded(r[control]) - bounded(r["ab"]) for r in rows) for rows in selected]
        savings[control] = contrast(totals, counts, 0.975 if primary and control != "b" else 0.95)
    return {"n": sum(counts), "arms": results, "savings": savings}


def by_view(samples, starts):
    """The third view cannot influence the choice of a confirmation time on the second view."""
    hits = {h: [] for h in HISTORIES}
    for seed, rows in zip(starts, samples, strict=True):
        validation, test = (NOVEL[(seed + j) % 3] for j in (1, 2))
        lookup = {(r["swap"], r["background"], r["side"], r["view"]): r for r in rows}
        for (swap, bg, i, v), row in lookup.items():
            if v != validation or not lost(row):
                continue
            other = lookup[swap, bg, i, test]
            for h in HISTORIES:
                t = row["arms"]["new"][h]["wait"]
                hits[h].append(
                    None
                    if t is None
                    else other["arms"]["new"][h]["counts"][CHECKS.index(t) + 1] == 2
                )
    return {
        h: {"n": len(q), "reached": sum(v is not None for v in q), "confirmed": q.count(True)}
        for h, q in hits.items()
    }


def report(samples, seeds=SEEDS):
    check(samples, seeds)
    ordered = [samples[str(s)] for s in seeds]

    def group(role="a", novel=True):
        return [[r for r in rows if r["role"] == role and r["novel"] == novel] for rows in ordered]

    def subset(rows, fn):
        return [[r for r in panel if fn(r)] for panel in rows]

    a = group()
    b = group("b")
    d = group("d")
    stable = subset(a, lost)
    primary = describe(stable, "repeat", True)
    breakdown = {
        "simple": describe(subset(a, lambda r: lost(r, stable=False)), "repeat"),
        "known": describe(subset(group(novel=False), lost), "repeat"),
        "all": describe(a, "repeat"),
        "new": describe(subset(stable, lambda r: not r["reserved"]), "new"),
        "other": describe(d, "other"),
        "aid": describe(subset(stable, lambda r: r["status"]["aid"] == 2), "repeat"),
        "unaided_failure": describe(subset(stable, lambda r: r["status"]["aid"] < 2), "repeat"),
    }
    for h in ("fresh", "cb", "b"):
        matched = subset(
            stable, lambda r, h=h: r["status"]["after"] == r["arms"]["repeat"][h]["counts"][0]
        )
        breakdown["same_" + h] = describe(matched, "repeat")

    def gain(rows, key):
        return mean(bounded(r["arms"][key]["cb"]) - bounded(r["arms"][key]["ab"]) for r in rows)

    extra = estimate([gain(x, "repeat") - gain(y, "other") for x, y in zip(a, d, strict=True)])
    old = [r["status"] for rows in a for r in rows]
    return {
        "primary": primary,
        "robust": all(
            primary["savings"][k]["decision"] == "faster"
            and primary["savings"][k]["interval"][0] > 6
            for k in ("fresh", "cb")
        ),
        "acquisition": {
            "n": len(old),
            "initial": sum(q["acquired"] == 2 for q in old),
            "stable": sum(q["acquired"] == q["prior"] == 2 for q in old),
            "lost": sum(q["acquired"] == 2 and q["after"] < 2 for q in old),
            "stable_lost": sum(map(len, stable)),
        },
        "subgroups": breakdown,
        "advantage_for_A": extra,
        "test": by_view(a, seeds),
        "second": {
            k: {h: history([r["arms"][k][h] for rows in b for r in rows]) for h in HISTORIES}
            for k in ("repeat", "new", "other")
        },
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("cases", type=Path)
    p.add_argument("summary", type=Path)
    args = p.parse_args()
    result = report(read(args.cases))
    write(args.summary, result)
    print(json.dumps(result["primary"]))
