"""Recount stability, transfer and retained acquisition directly from archived bit masks."""

import csv
import gzip
from collections import defaultdict
from itertools import groupby, product
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "results"


def rows(name):
    with gzip.open(ROOT / (name + ".csv.gz"), "rt") as fp:
        yield from csv.DictReader(fp)


def check(ok, key):
    if not ok:
        raise ValueError(f"Mismatch at {key}")


def mask(code):
    result = 0
    x = int(code, 16)
    while x:
        result |= x & ((1 << 64) - 1)
        x >>= 64
    return result.bit_count()


def paired(rows):
    return groupby(rows, lambda r: r["id"])


def primary():
    responses = {(r["id"], r["side"]): r for r in rows("responses")}
    tests = {r["id"]: r for r in rows("runs")}
    phases = ("immediate", "rest", "late")
    check(len(tests) == 928 and len(responses) == 1856, "main count")
    for run, batch in paired(rows("windows")):
        record = tests.pop(run)
        data = {}
        blank = 0
        for r in batch:
            if not r["C"]:
                continue
            for layer in "SITC":
                check(mask(r[layer]) == int(r[layer + "_active"]), run)
            if not r["view"]:
                blank += int(r["spikes"])
            else:
                data[r["phase"], r["view"], r["side"]] = r
        check(blank == int(record["blank_spikes"]), run)
        transfers = {}
        for stage in ("pre", *phases):
            transfer = True
            for i, j in (("0", "1"), ("1", "0")):
                direct = int(data[stage, "shift", i]["C"], 16) & ~int(
                    data[stage, "shift", j]["C"], 16
                )
                counts = [
                    (direct & int(data[stage, "two", k]["C"], 16)).bit_count() for k in (i, j)
                ]
                transfer &= counts[0] > counts[1]
            transfers[stage] = transfer
            check(transfer == int(record[stage]), (run, stage))
        maintained = True
        for i, j in (("0", "1"), ("1", "0")):
            good = not blank
            bits = (1 << 512) - 1
            for stage, v in product(phases, ("shift", "two")):
                for layer in ("S", "C"):
                    good &= 0 < mask(data[stage, v, i][layer]) < 58
                if stage != "immediate":
                    bits &= int(data[stage, v, i]["C"], 16) & ~int(data[stage, v, j]["C"], 16)
            maintained &= bool(bits)
            check(good == int(responses.pop((run, i))["stable"]), run)
        check(
            int(record["acquired"])
            == int(
                not blank
                and not transfers["pre"]
                and transfers["rest"]
                and transfers["late"]
                and maintained
            ),
            run,
        )
    check(not tests and not responses, "incomplete main")


def recovery():
    trials = {r["id"]: r for r in rows("recovery/runs")}
    stable = defaultdict(list)
    for run, batch in paired(rows("recovery/probes")):
        record = trials.pop(run)
        keys = record["series"], record["model"], record["seed"], record["family"]
        good = [True, True]
        for r in batch:
            for layer in "SITC":
                check(mask(r[layer]) == int(r[layer + "_active"]), run)
            if r["view"] == "empty":
                check(not int(r["spikes"]), run)
            elif int(r["pause_ms"]) >= 0:
                good[int(r["side"])] &= all(0 < mask(r[l]) < 58 for l in ("S", "C"))
        stable[keys].append(good)
    check(not trials and len(stable) == 144, "recovery")
    for r in rows("recovery/bundle"):
        k = r["series"], r["model"], r["seed"], r["family"]
        a, b = stable.pop(k)
        check(int(r["stable"]) == sum(x and y for x, y in zip(a, b, strict=True)), k)
    check(not stable, "incomplete recovery")


if __name__ == "__main__":
    primary()
    recovery()
    print("928 primary and 288 recovery sessions checked.")
