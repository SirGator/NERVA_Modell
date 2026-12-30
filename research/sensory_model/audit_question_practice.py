"""Identify the new questions by native spike addresses and count each comparison case by case."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal
from sensory_organization.trials import read

from .audit_glyph_roles import INDEX, PANELS, VIEWS, banks
from .audit_question_layout import ROOT
from .audit_question_memory import outcome
from .audit_question_spacing import verify_entry
from .cohort import batches, records

SEEDS = range(31400, 31428)
GROUPS = ("novel", "uf")
ORDERS = ("original", "flip")
MODES = ("short", "long", "old1", "old96", "new96")
PAIRS = ["ab", "de", "kn", "lp", "oq", "ts", "vz"]
NAMES = {"-".join(k) for k in product(GROUPS, ORDERS, MODES)}


def lookup(n, group, glyphs):
    if group == "uf":
        return glyphs["adklotv", "legacy"]
    pair = PAIRS[(n - 31400) % 7]
    questions = {}
    for c, q, alphabet in zip(pair, "wg", PANELS.values(), strict=True):
        key = INDEX[alphabet.index(c)]
        reference = glyphs[alphabet, "legacy"]
        for v in VIEWS:
            questions[v, q] = reference[v, key]
    return questions


def count(row, comparison):
    steps = row["masks"]
    ref = comparison["masks"]
    first, early, last = steps["96"], steps["192"], steps[max(steps, key=int)]

    def passed(a, b, metric):
        return [
            bool(a["first"][metric] & b["first"][metric] & b["second"][metric] & (1 << j))
            for j in range(9 if metric == "transfer" else 18)
        ]

    old = passed(ref["96"], ref["384"], "correct")
    here = passed(first, last, "correct")
    return {
        "initial": first["first"]["correct"].bit_count(),
        "early": sum(passed(first, early, "correct")),
        "old": last["first"]["correct"].bit_count(),
        "new": last["second"]["correct"].bit_count(),
        "joint": sum(here),
        "internal": sum(passed(first, last, "internal")),
        "transfer": sum(passed(first, last, "transfer")),
        "gained": sum(a and not b for a, b in zip(old, here, strict=True)),
        "lost": sum(b and not a for a, b in zip(old, here, strict=True)),
    }


def summarize(starts):
    totals = {}
    difference = {}
    for n, rows in starts.items():
        scores = {}
        for name, value in rows.items():
            group, order, label = name.split("-")
            ref = rows[f"{group}-{order}-old96"]
            values = count(value, ref)
            scores.setdefault(group, Counter())[label] += values["joint"]
            keys = [group, group + "-" + order]
            if group == "novel":
                keys.append(PAIRS[(int(n) - 31400) % 7])
            for k in keys:
                totals.setdefault(k, {}).setdefault(label, Counter()).update(values)
        difference[n] = {g: {k: t["old96"] - v for k, v in t.items()} for g, t in scores.items()}
    return totals, difference


def check_prefix(block):
    for group, order in product(GROUPS, ORDERS):
        label = f"{group}-{order}-"
        for w in (0, 1):
            short = block[label + "short"]["records"][w]["response"]
            for mode in MODES:
                r = block[label + mode]["records"][w]["response"]
                common = 288 if mode in ("long", "new96") else 192
                if r["trajectory"] != short["trajectory"] or any(
                    r[k][:common] != short[k][:common] for k in ("training", "boundaries")
                ):
                    raise ValueError("the common practice history changed")


def audit(rows, x, raster, *, seeds=SEEDS):
    glyphs = banks(raster)
    counts = Counter()
    if set(x["means"]) != NAMES or set(x["starts"]) != set(map(str, seeds)):
        raise ValueError("unapproved conditions")
    for seed, (n, block) in zip(seeds, batches(rows), strict=True):
        names = {r["description"]["name"]: r for r in block}
        if (
            seed != n
            or len(block) != len(NAMES)
            or set(names) != NAMES
            or set(x["starts"][str(n)]) != NAMES
        ):
            raise ValueError("missing start or treatment")
        for name, row in names.items():
            group, order, mode = name.split("-")
            d = row["description"]
            cycle = {"start": 31400, "pairs": PAIRS} if group == "novel" else None
            if d["spec"].get("question_pairs") != cycle:
                raise ValueError("different mapping of new questions")
            sample = row | {"description": d | {"name": f"source-{order}-{mode}"}}
            verify_entry(sample, x["starts"][str(n)][name], lookup(n, group, glyphs), counts)
        check_prefix(names)
    for k in NAMES:
        values = [outcome(rows[k]) for rows in x["starts"].values()]
        assert_equal(x["means"][k], {f: mean(v[f] for v in values) for f in values[0]})
    if summarize(x["starts"]) != (x["totals"], x["difference"]):
        raise ValueError("different paired counts")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--signals", type=Path, default=ROOT / "glyph-field.jsonl.xz")
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.signals)))
