"""Independently match images and recompute waits, censoring and primary intervals from spikes."""

import random
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

from .audit_confirmation import fires
from .trials import read


def grouped(trials):
    responses = {}
    for row in trials:
        order, h, k = row["description"]["name"].split("-")
        for w, record in enumerate(row["records"]):
            key = row["description"]["seed"], int(order), h, k, w
            if key in responses:
                raise ValueError("duplicate arm")
            responses[key] = {part["step"]: part for part in record["response"]["series"]}
    return responses


def index(r):
    v = ("base", "zoom", "font", "zoom2", "joint", "bold").index(r["view"])
    return 2 * v + r["side"] + {"a": 0, "b": 6, "d": 12}[r["role"]]


def panel(data, s, r, h, k, ports):
    role = r["role"]
    q = index(r)
    bg = r["background"]
    worlds = (bg, 2 + bg) if role == "b" else (2 * bg, 2 * bg + 1)
    actual = [data[s, r["swap"], h, k, w] for w in worlds]
    start = {"ab": 72, "cb": 72, "b": 36, "fresh": 0}[h]
    offset = 2 if role == "b" else 0
    expected = [ports[offset + r["side"]], ports[offset + 1 - r["side"]]]

    def total(when, muted=False):
        count = 0
        for trace, goal in zip(actual, expected, strict=True):
            checkpoint = trace[when]
            values = checkpoint["intervention"]["muted"] if muted else checkpoint["responses"]
            count += int(fires(values[q]) == goal)
        return count

    if role == "a" and h == "ab" and k == "repeat":
        status = {"acquired": total(36), "after": total(72), "aid": total(72, True)}
        if 30 in actual[0]:
            status.update(prior=total(30), pre_loss=total(66))
        if status != r["status"]:
            raise ValueError("acquisition or loss mismatch")
    if role == "b" and h == "ab" and k == "repeat" and total(72) != r["status"]["after"]:
        raise ValueError("second skill mismatch")
    scores = [total(start + dt) for dt in range(0, 37, 6)]
    i = "".join(map(str, scores)).find("22")
    result = {"counts": scores, "wait": None if i < 0 else i * 6, "follow": total(start + 48)}
    if result != r["arms"][k][h]:
        raise ValueError((s, h, k, q, "learning curve mismatch"))
    return result


def compare(raw, cases, summary=None):
    data = grouped(raw)
    seeds = sorted(map(int, cases))
    if seeds != list(range(29820, 29868) if summary is not None else range(29800, 29808)):
        raise ValueError("wrong cohort")
    if len(data) != len(seeds) * 96:
        raise ValueError("invalid number of worlds")
    records = []
    checks = Counter()
    for s in seeds:
        ports = list(range(4))
        random.Random(f"ports/{s}").shuffle(ports)
        ids = set()
        current = Counter()
        for r in cases[str(s)]:
            key = r["swap"], index(r), r["background"]
            if key in ids:
                raise ValueError("duplicate case")
            ids.add(key)
            for k, group in r["arms"].items():
                for h in group:
                    answer = panel(data, s, r, h, k, ports)
                    checks["curves"] += 1
                    if k != "repeat" or r["role"] != "a" or index(r) < 6:
                        continue
                    a = r["status"]
                    if a["acquired"] != 2 or a["after"] == 2:
                        continue
                    if summary is not None and (a["prior"] != 2 or a["pre_loss"] == 2):
                        continue
                    if h == "ab":
                        current["count"] += 1
                    # Count complete 6-example intervals at risk before a confirmed run.
                    current[h] += 6 * sum(
                        "22" not in "".join(map(str, answer["counts"][: j + 2])) for j in range(5)
                    )
                    current[h + "_hit"] += int(answer["wait"] is not None)
        if ids != set(product((0, 1), range(24), (0, 1))):
            raise ValueError("incorrect panel")
        checks["images"] += len(ids)
        records.append(current)
    totals = sum(records, Counter())
    checks["lost"] = totals["count"]
    if summary is not None:
        main = summary["primary"]
        draws = np.random.default_rng(20261230).integers(len(records), size=(99999, len(records)))

        def drawn(field):
            return np.array([v[field] for v in records], dtype=np.int64)[draws].sum(axis=1)

        n = drawn("count")
        if totals["count"] != main["n"] or not main["n"]:
            raise ValueError("wrong loss selection")
        for h in ("fresh", "cb", "b", "ab"):
            result = main["arms"][h]
            if result["reached"] != totals[h + "_hit"] or not np.isclose(
                result["mean"], totals[h] / main["n"], rtol=0, atol=1e-10
            ):
                raise ValueError("different bounded waits")
        for h in ("fresh", "cb"):
            delta = drawn(h) - drawn("ab")
            ci = np.quantile(delta[n > 0] / n[n > 0], [0.0125, 0.9875])
            if not np.allclose(ci, main["savings"][h]["interval"], rtol=0, atol=1e-10):
                raise ValueError("interval mismatch")
            checks["intervals"] += 1
    return dict(checks)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("cases", type=Path)
    p.add_argument("summary", type=Path, nargs="?")
    a = p.parse_args()
    print(compare(read(a.archive), read(a.cases), read(a.summary) if a.summary else None))
