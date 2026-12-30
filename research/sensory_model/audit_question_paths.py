"""Independently replay both interventions and classify pairs one at a time."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_glyph_roles import banks
from .audit_question_confirmation import checks
from .audit_question_memory import reference
from .audit_question_shift import ROOT, counts, same_later_training
from .cohort import batches, records

SEEDS = range(31580, 31604)
ORDERS = ("original", "flip")
NAMES = {
    f"target-{order}-{history}-{mode}"
    for order, history, mode in product(ORDERS, ("previous", "opposite"), ("cap", "shift"))
}


def classification(x, y):
    # Return one exclusive outcome even for cases that failed at acquisition.
    p, q = x["returned"], y["returned"]
    return {
        "initial": x["initial"],
        "eligible": x["eligible"],
        "shift_only": p and not q,
        "cap_only": q and not p,
        "shared": p and q,
        "neither": not (p or q),
        **{
            f"{mode}_{key}": r[key]
            for mode, r in (("cap", y), ("shift", x))
            for key in ("simple", "new", "joint", "both")
        },
    }


def recount(starts):
    all_starts = {}
    totals = {}
    for seed, block in starts.items():
        local = {}
        for order, metric in product(ORDERS, ("transfer", "internal", "correct")):
            before, reverse = [block[f"target-{order}-{k}"] for k in ("previous", "opposite")]
            length = 3 if metric == "transfer" else 6
            for index in range(3 * length):
                view = ("zoom2", "joint", "bold")[index // length]
                outcome = classification(
                    *(counts(before, reverse, t, metric, index) for t in ("g0p55", "q130"))
                )
                for k in ("all", view, order):
                    for groups in (local, totals):
                        groups.setdefault(k, {}).setdefault(metric, Counter()).update(outcome)
        all_starts[seed] = local
    return all_starts, totals


def thresholds(table):
    def result(values, cases, minimum):
        gain = sum(values)
        wins = len([v for v in values if v > 0])
        return {
            "cases": cases,
            "gain": gain,
            "wins": wins,
            "passed": gain >= minimum and wins >= 12,
        }

    decision = {}
    for key in ("cap_only", "shift_only"):
        decision[key] = result([row["all"]["correct"][key] for row in table.values()], 864, 44)
    for name, sign in (("bold", 1), ("joint", -1)):
        sample = [row[name]["correct"] for row in table.values()]
        decision[name] = result([sign * (r["shift_only"] - r["cap_only"]) for r in sample], 288, 29)
    return decision


def verify_pair(rows, name, seed, book, totals):
    opposite = name.endswith("opposite")
    runs = {}
    answers = {}
    for mode in ("shift", "cap"):
        row = rows[name + "-" + mode]
        s = row["description"]["spec"]
        checks()["physical-target"](s | {"program": "SSNNNN", "retrieval": None})
        limit = {"question": 1.3} if mode == "cap" else None
        changes = {"g0p55": {"gate": 0.0, "prediction": 0.55}} if mode == "shift" else None
        r = [item["response"] for item in row["records"]]
        if (
            len(r) != 2
            or s["program"] != ("NNNNNN" if opposite else "SSNNNN")
            or s["layout"] != "legacy"
            or s["flip"] != ("-flip-" in name)
            or s["retrieval"] != limit
            or s.get("threshold_probes") != (list(changes.values()) if changes else None)
            or any(t in s["config"] for t in ("slow", "clock", "dual"))
            or any(
                z["seed"] != seed
                or z["cells"] != 675
                or z["contacts"] != 20192
                or not same_config(z["timed_visual"], s["config"])
                for z in r
            )
        ):
            raise ValueError("unexpected visual network or intervention")
        runs[mode] = r
        answers[mode] = reference(
            r, seed, "physical", book, totals, retrieval=limit, opposite=opposite, shifts=changes
        )["masks"]
    for a, b in zip(runs["shift"], runs["cap"], strict=True):
        if any(
            a[k] != b[k]
            for k in ("training", "boundaries", "weights", "trajectory", "timed_visual")
        ):
            raise ValueError("interventions begin from different networks")
        if b["retrieval"]["weights"][1] != a["weights"][1]:
            raise ValueError("motor intervention during recall")
    return runs["shift"], answers["shift"] | {"q130": answers["cap"]["288"]}


def audit(rows, x, raster):
    glyphs = banks(raster)["adklotv", "legacy"]
    flipped = {(v, {"g": "w", "w": "g"}.get(k, k)): z for (v, k), z in glyphs.items()}
    counters = Counter()
    starts = {}
    for expected, (n, group) in zip(SEEDS, batches(rows), strict=True):
        table = {r["description"]["name"]: r for r in group}
        if n != expected or len(group) != 8 or set(table) != NAMES:
            raise ValueError("different starts or interventions")
        block = {}
        for order in ORDERS:
            inputs = flipped if order == "flip" else glyphs
            records_by_history = []
            for history in ("previous", "opposite"):
                key = f"target-{order}-{history}"
                runs, block[key] = verify_pair(table, key, n, inputs, counters)
                records_by_history.append(runs)
            same_later_training(*records_by_history)
        starts[str(n)] = block
    if starts != x["starts"]:
        raise ValueError("wrong answers for a matched history")
    table, totals = recount(starts)
    if table != x["counts"] or totals != x["means"] or thresholds(table) != x["decisions"]:
        raise ValueError("different overlap, totals or registered comparison")
    return dict(counters)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(ROOT / "glyph-field.jsonl.xz")))
