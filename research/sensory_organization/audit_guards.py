"""Reconstruct selected contacts, motor decisions, lost cases and paired intervals."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from itertools import product
from pathlib import Path

import numpy as np

from .audit_confirmation import fires
from .audit_draw import Draw
from .trials import read


@cache
def orders(seed):
    rng = Draw(seed ^ 0x455B209B)
    blocks = []
    for first in range(0, 1920, 60):
        for begin, end in ((0, 48), (48, 60)):
            block = list(range(first + begin, first + end))
            rng.shuffle(block)
            blocks.append(block)
    return blocks


def audit_contacts(seed, response, method, threshold=0.0):
    g = response.get("guard")
    if method == "free":
        if g is not None:
            raise ValueError("fixed weights in free control")
        return 0
    before, after = g["past"], g["at_split"]
    latest = response["series"][-1]["guarded_motor"]
    if {len(before), len(after), len(latest)} != {1920}:
        raise ValueError("incomplete banks")
    kind = method.split("-")[0] if method != "random" else "decreased"
    chosen = []
    for group in orders(seed):
        changed = [
            i
            for i in group
            if {
                "decreased": before[i] - after[i] > threshold,
                "increased": after[i] > before[i],
                "changed": after[i] != before[i],
            }[kind]
        ]
        chosen.extend(group[: len(changed)] if method.endswith("random") else changed)
    if sorted(chosen) != g["selected"] or any(latest[i] != after[i] for i in chosen):
        raise ValueError("wrong contact choice, shuffle or fixed weight")
    return len(chosen)


def recount_panel(ports, responses, role):
    if len(responses) != 4 or any(
        len(row) != 25 or fires(row[-1]) is not None for row in responses
    ):
        raise ValueError("invalid or noisy panel")
    b = role == "b"
    start = {"a": 6, "b": 12, "d": 18}[role]
    result = set()
    for q, background in product(range(6), range(2)):
        x, y = (background, background + 2) if b else (2 * background, 2 * background + 1)
        expected = 2 * b + q % 2
        if (
            fires(responses[x][start + q]) == ports[expected]
            and fires(responses[y][start + q]) == ports[expected ^ 1]
        ):
            result.add((q, background))
    return result


def compare_intervals(report, values):
    draws = np.random.default_rng(20261230).integers(32, size=(99999, 32))
    for mode in ("motor", "both"):
        contrasts = (
            np.array(
                [
                    values[s, mode + "-decreased-repeat"]["both"]
                    - values[s, mode + "-random-repeat"]["both"]
                    for s in range(30120, 30152)
                ]
            )
            / 48
        )
        bounds = np.quantile(contrasts[draws].mean(axis=1), [0.0125, 0.9875])
        record = report["primary"][mode]
        if (
            not np.allclose(bounds, record["interval"], rtol=0, atol=1e-10)
            or abs(record["mean"] - contrasts.mean()) > 1e-10
            or record["n"] != 32
            or record["coverage"] != 0.975
        ):
            raise ValueError("incorrect paired interval")


def recount(archive, report, pilot=False, strength=False):
    totals = Counter()
    values = defaultdict(Counter)
    found = set()
    for trial in archive:
        d = trial["description"]
        seed = d["seed"]
        swap, variant = d["name"].split("-", 1)
        mode, method = ("motor", variant) if strength else variant.split("-", 1)
        branch = "repeat"
        if not pilot:
            method, branch = method.split("-")
        ident = seed, swap, mode, method, branch
        if ident in found:
            raise ValueError("duplicate simulation")
        found.add(ident)
        ports = list(range(4))
        random.Random(f"ports/{seed}").shuffle(ports)
        runs = [r["response"] for r in trial["records"]]
        for r in runs:
            if [x["step"] for x in r["series"]] != [0, 36, 72, 108]:
                raise ValueError("wrong intervention time")
        cutoff = 0.0
        choice = method
        if strength and method != "free":
            cutoff = int(method[-1]) / 256
            choice = "random" if method.startswith("random") else "decreased"
            if d["spec"]["guard"]["minimum"] != cutoff:
                raise ValueError("wrong threshold")
        contacts = sum(audit_contacts(seed, r, choice, cutoff) for r in runs)
        totals["checked_contacts"] += contacts
        initial, before, current = ([r["series"][t]["responses"] for r in runs] for t in (1, 2, 3))
        tests = {variant: current}
        if pilot and mode == "both" and method == "free":
            tests["baseline"] = before
            for name in (
                "old_both",
                "old_motor",
                "old_inner",
                "old_decreased",
                "old_increased",
                "release",
            ):
                tests[name] = [r["series"][3]["cross"][name] for r in runs]
            if tests["release"] != current or tests["old_both"] != before:
                raise ValueError("irreversible crossing")
        for role in ("a" if branch == "repeat" else "d", "b"):
            first = recount_panel(ports, initial, role)
            prior = recount_panel(ports, before, role)
            if role != "a" and first or role == "d" and prior:
                raise ValueError("future assignment detected")
            key = "target" if not pilot and role != "b" else role
            now = recount_panel(ports, current, role)
            for name, responses in tests.items():
                end = recount_panel(ports, responses, role)
                tag = swap + "-" + name if pilot else name
                v = values[seed, tag]
                v[key] += len(end)
                v[key + "_kept"] += len(end & prior)
                v[key + "_gained"] += len(end - prior)
                v["both"] += len(end)
                if role != "b" and name == variant:
                    v["fixed"] += contacts
                if pilot:
                    v[key + "_lost"] += len(prior - end)
                    if role == "a":
                        v["back"] += len((first - prior) & end)
                    if role == "b" and name in (
                        "old_motor",
                        "old_inner",
                        "old_decreased",
                        "old_increased",
                        "old_both",
                    ):
                        totals["restored_" + name] += len((prior - now) & end)
                        if name == "old_both":
                            totals["lost"] += len(prior - now)
                else:
                    v[key + "_pre"] += len(prior)
                    v["change"] += len(end) - len(prior)
                totals["switches"] += 12
    if strength:
        seeds = range(30110, 30118)
        methods = ["free", *(f"{k}{i}" for k in ("guard", "random") for i in [0, 2, 3, 4, 5, 6, 8])]
    elif pilot:
        seeds = range(30110, 30118)
        methods = [
            "free",
            "decreased",
            "increased",
            "changed",
            "decreased-random",
            "increased-random",
            "changed-random",
        ]
    else:
        seeds = range(30120, 30152)
        methods = ["free", "decreased", "random"]
    if found != set(
        product(
            seeds,
            "01",
            ("motor",) if strength else ("both", "motor"),
            methods,
            ("repeat",) if pilot else ("repeat", "other"),
        )
    ):
        raise ValueError("wrong cohort")
    if set(values) != {(int(s), k) for s, t in report["starts"].items() for k in t}:
        raise ValueError("unmatched start")
    for (s, k), v in values.items():
        fields = report["starts"][str(s)][k]
        if set(fields) != set(v):
            raise ValueError("missing estimates")
        for field, n in v.items():
            denom = 4 if field == "fixed" else 24 if field in ("both", "change") else 12
            if abs(n / (denom if pilot else 2 * denom) - fields[field]) > 1e-10:
                raise ValueError((s, k, field))
            totals["estimates"] += 1
    if not pilot and not strength:
        compare_intervals(report, values)
    return dict(totals, runs=len(found) * 4)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("report", type=Path)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--pilot", action="store_true")
    group.add_argument("--strength", action="store_true")
    args = p.parse_args()
    print(recount(read(args.archive), read(args.report), args.pilot, args.strength))
