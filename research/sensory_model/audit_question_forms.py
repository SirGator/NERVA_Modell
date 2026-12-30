"""Independently replay every treatment and match the actual first 96 lessons and weights."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal
from sensory_organization.trials import read

from .audit_glyph_roles import banks
from .audit_question_layout import ROOT
from .audit_question_memory import outcome
from .audit_question_practice import lookup
from .audit_question_spacing import verify_entry
from .cohort import batches, records

SEEDS = range(31480, 31492)
PAIRS = ("ab", "de", "kn", "lp", "oq", "ts", "vz")
ORDERS = ("original", "flip")
ARMS = ("old1", "old96")
NAMES = {"-".join(k) for k in product(PAIRS, ORDERS, ARMS)}


def histories(items):
    for w in (0, 1):
        ref = items["ab-original-old96"]["records"][w]["response"]
        for pair, order in product(PAIRS, ORDERS):
            a, b = [items[f"{pair}-{order}-{k}"]["records"][w]["response"] for k in ARMS]
            if (
                ref["trajectory"][0]["weights"] != a["trajectory"][0]["weights"]
                or ref["training"][:96] != a["training"][:96]
                or ref["boundaries"][:96] != a["boundaries"][:96]
            ):
                raise ValueError("the first learned state depends on the later questions")
            if (
                a["trajectory"] != b["trajectory"]
                or a["training"][:192] != b["training"][:192]
                or a["boundaries"][:192] != b["boundaries"][:192]
            ):
                raise ValueError("measurements changed before the two schedules diverged")


def counts(arms):
    def solved(step, metric, i):
        return bool(step[metric] & (1 << i))

    def cases(states, metric):
        traits = (states["96"]["first"], states["384"]["first"], states["384"]["second"])
        return {
            i
            for i in range(9 if metric == "transfer" else 18)
            if all(solved(s, metric, i) for s in traits)
        }

    outcomes = [cases(states, "correct") for states in arms]
    for j, states in enumerate(arms):
        yield {
            "initial": states["96"]["first"]["correct"].bit_count(),
            "old": states["384"]["first"]["correct"].bit_count(),
            "new": states["384"]["second"]["correct"].bit_count(),
            "joint": len(outcomes[j]),
            "internal": len(cases(states, "internal")),
            "transfer": len(cases(states, "transfer")),
            "unique": len(outcomes[j] - outcomes[1 - j]),
        }


def recount(starts):
    totals = {k: {a: Counter() for a in ARMS} for k in (*PAIRS, "all")}
    differences = {}
    for n, rows in starts.items():
        delta = Counter()
        for pair, order in product(PAIRS, ORDERS):
            arms = [rows[f"{pair}-{order}-{k}"]["masks"] for k in ARMS]
            for k, values in zip(ARMS, counts(arms), strict=True):
                totals[pair][k].update(values)
                totals["all"][k].update(values)
                delta[pair] += values["unique"] if k == "old1" else -values["unique"]
        differences[n] = dict(delta)
    return {p: {k: dict(v) for k, v in arms.items()} for p, arms in totals.items()}, differences


def decisions(d):
    out = {}
    for label, margin, denominator in [("kn_vs_oq", 44, 432), ("pooled", 152, 3024)]:
        gains = [
            (p["kn"] - p["oq"] if label == "kn_vs_oq" else sum(p[k] for k in PAIRS))
            for p in d.values()
        ]
        positive = len([x for x in gains if x >= 1])
        out[label] = {
            "gain": sum(gains),
            "cases": denominator,
            "wins": positive,
            "passed": sum(gains) >= margin and positive >= 9,
        }
    return out


def audit(rows, x, raster, *, seeds=SEEDS):
    glyphs = banks(raster)
    runs = Counter()
    if set(x["means"]) != NAMES or set(x["starts"]) != set(map(str, seeds)):
        raise ValueError("wrong coverage")
    for seed, (n, batch) in zip(seeds, batches(rows), strict=True):
        by_name = {item["description"]["name"]: item for item in batch}
        results = x["starts"][str(n)]
        if seed != n or len(batch) != len(NAMES) or set(by_name) != NAMES or set(results) != NAMES:
            raise ValueError("incomplete set of questions")
        histories(by_name)
        for name, row in by_name.items():
            pair, order, k = name.split("-")
            d = row["description"]
            if (
                d["spec"]["question_pairs"] != {"start": 31480, "pairs": [pair]}
                or len(row["records"]) != 2
            ):
                raise ValueError("incorrect question assignment")
            sample = row | {"description": d | {"name": f"source-{order}-{k}"}}
            # The earlier audit indexes the seven raster pairs by position.
            pixels = lookup(31400 + PAIRS.index(pair), "novel", glyphs)
            verify_entry(sample, results[name], pixels, runs)
    if recount(x["starts"]) != (x["totals"], x["difference"]):
        raise ValueError("different case counts")
    if len(seeds) == 12 and decisions(x["difference"]) != x["decisions"]:
        raise ValueError("changed preregistered decisions")
    for k in NAMES:
        outcomes = [outcome(rows[k]) for rows in x["starts"].values()]
        assert_equal(
            {key: mean(row[key] for row in outcomes) for key in outcomes[0]}, x["means"][k]
        )
    return dict(runs)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--signals", type=Path, default=ROOT / "glyph-field.jsonl.xz")
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.signals)))
