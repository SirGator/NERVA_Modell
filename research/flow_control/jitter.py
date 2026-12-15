"""Confirm the eight-link timing contrast without changing the decoding times."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from link_learning.analysis import check
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

from .depth import parse
from .effects import estimate
from .study import BIN, manifest
from .transfer import run, schedule

ARMS = ("out", "train", "grouped", "uncapped", "shuffled", "fixed")


def design():
    for (group, off), i, j, arm in product((("one", 0), ("two", 10)), range(1, 7), range(1, 5), ARMS):
        seed, family = 84600 + off + i, 8460 + off + j
        yield {
            "id": f"{seed}-{family}-{arm}",
            "group": group,
            "seed": seed,
            "family": family,
            "arm": arm,
        }


def timing(s):
    mode = s["arm"]
    data, fields, paths, tags = schedule({**s, "arm": "out" if mode == "out" else "train"})
    frames = data["job"]["frames"]
    if mode == "uncapped":
        data["limits"] = []
    elif mode == "fixed":
        data["job"]["plastic"] = False
    elif mode == "grouped":
        for f in frames:
            if not f["probe"]:
                p = f["pulses"]
                f["pulses"] = [(p[i // 16 * 16][0], j) for i, (_, j) in enumerate(p)]
    elif mode == "shuffled":
        control = schedule({**s, "arm": "scramble"})[0]["job"]["frames"]
        for f, c in zip(frames, control, strict=True):
            if not f["probe"]:
                f["pulses"] = [(t, j) for (t, _), (_, j) in zip(f["pulses"], c["pulses"], strict=True)]
    return data, fields, paths, tags


def summarize(tables):
    graphs = defaultdict(set)
    for r in tables["runs"]:
        graphs[r["seed"]].add(r["graph"])
    check(all(len(x) == 1 for x in graphs.values()), "unpaired graph")
    gates = {}
    for group in ("one", "two"):
        rates = {}
        for arm in ARMS:
            samples = defaultdict(list)
            for r in tables["cases"]:
                if r["depth"] == 8 and r["group"] == group and r["arm"] == arm:
                    samples[r["radius"]].append(r)
            rows = samples[700]
            keys = ["held", "strict", "clean", "omit", "cut", "sham", "same_first"]
            check(len(rows) == 48 and len(samples[0]) == 48, "denominator")
            equal = sum(all(x[k] == y[k] for k in keys) for x, y in zip(rows, samples[0], strict=True))
            counts = {k: sum(r[k] for r in rows) for k in keys}
            tables["summary"].append(
                {
                    "group": group,
                    "arm": arm,
                    "n": len(rows),
                    "equal": equal,
                    "exact": sum(r["strict"] for r in samples[0]),
                    **counts,
                }
            )
            if arm == "train":
                ok = (
                    counts["strict"] >= 24
                    and counts["same_first"] == 48
                    and counts["sham"] - counts["cut"] >= 5
                )
            pairs = defaultdict(list)
            for r in rows:
                pairs[r["id"]].append(r)
            check(all([r["cue"] for r in v] == [0, 1] for v in pairs.values()), "cases")
            rates[arm] = crossed(
                [p[0] for p in pairs.values()],
                lambda x, t=pairs: sum(c["strict"] for c in t[x["id"]]) / 2,
            )
        effects = {}
        for arm in ARMS:
            if arm == "train":
                continue
            stats = estimate(rates["train"] - rates[arm])
            tables["effects"].append({"group": group, "control": arm, **stats})
            effects[arm] = stats["mean"] >= 0.1 and stats["lo"] > 0
        gates[group] = {
            "primary": ok and all(effects[k] for k in ("out", "fixed", "shuffled")),
            "per_cell": effects["grouped"],
            "added_budget": effects["uncapped"],
        }
    return gates


def launch(raw, folder, workers):
    raw.mkdir(parents=True)
    jobs = list(design())
    meta = manifest(jobs, workers)
    lab.save(raw / "manifest.json.gz", meta)
    lab.BIN = BIN
    with ThreadPoolExecutor(workers) as pool:
        status = {}
        for i, (name, cost) in enumerate(pool.map(lambda s: run(raw, s, timing), jobs), 1):
            status[name] = cost
            if i % 48 == 0:
                print(i, len(jobs), flush=True)
    lab.save(raw / "failures.json", {k: v for k, v in status.items() if v.get("reason")})
    check(
        len(status) == len(jobs)
        and checksum(BIN) == meta["binary"]
        and not lab.load(raw / "failures.json"),
        "runs",
    )
    tables = defaultdict(list)
    for s in jobs:
        parse(s, lab.load(raw / (s["id"] + ".json.gz")), tables, timing)
    gates = summarize(tables)
    folder.mkdir(parents=True, exist_ok=True)
    for key, rs in tables.items():
        write(folder / (key + (".csv" if key in ("summary", "effects") else ".csv.gz")), rs)
    lab.save(folder / "gates.json", gates)
    lab.save(folder / "manifest.json.gz", meta)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=5)
    a = p.parse_args()
    launch(a.raw, a.folder, a.workers)
