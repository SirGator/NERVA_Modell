"""Task-blind motor range on a fixed classroom history, never connected to a guest."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product
import json
import os
from pathlib import Path

from . import journal

SEEDS = (71, 72, 73)
MASSES = (0.25, 0.5, 1, 1.5, 2, 2.5, 3, 4, 6, 8)
BLOCK = 24


def outcome(row):
    """Distinguish a silent motor pair from an undecided decoder."""
    a, d = row["motor"]
    keys = row["keys"]
    if (any(type(x) is not int or x < 0 for x in (a, d)) or keys not in ([], ["a"], ["d"])
            or (a > d and keys != ["a"]) or (d > a and keys != ["d"])
            or (max(a, d) == 0 and keys)):
        raise ValueError("invalid A/D output")
    if keys:
        return keys[0]
    return "tie" if a else "silent"


def blocks(rows):
    if len(rows) != 4 * BLOCK:
        raise ValueError("four complete blocks required")
    return [dict(Counter(outcome(r) for r in rows[i:i+BLOCK]))
            for i in range(0, len(rows), BLOCK)]


def rank(results):
    """No expected answers, task prompts, or test histories are available here."""
    ranking = []
    for mass in MASSES:
        records = [results[(seed, mass)]["blocks"] for seed in SEEDS]
        counts = [min(b.get(k, 0) for k in ("a", "d", "silent")) for run in records for b in run]
        ranking.append((min(counts), sum(counts), mass))
    ranking.sort(reverse=True)
    return dict(order=ranking, selected=ranking[0][-1] if ranking[0][1] else None)


def sweep(source, dest, jobs):
    meta = journal.validated(source)
    cfg = meta["config"]
    if (meta["binary"] != journal.fingerprint() or meta["parent"] or meta["observations"] != 4*BLOCK
            or meta.get("social", {}).get("arm") != "interactive" or meta.get("document")
            or meta["mode"] != "tap" or meta["act_every"] != 1
            or cfg["keyboard"] != "ad" or cfg["seed"] != 71 or cfg["cells"] != 256
            or cfg["resolution"] != 64 or not cfg["rate_correction"] or not cfg["distributed"]
            or cfg["motor_scale"] != 8 / 102):
        raise ValueError("expected the original 96-step classroom run and observer")
    dest.mkdir()

    def one(seed, mass):
        config = dict(cfg, motor_scale=mass/102, seed=seed, bare=True, verify=False)
        original = seed == cfg["seed"] and config["motor_scale"] == cfg["motor_scale"]
        with journal.process(config) as (_, query, _):
            rows = [dict(keys=r["keys"], motor=r["motor"]) for _, r in
                    journal.replay(source, query, substitute=not original)]
        return dict(seed=seed, mass=mass, blocks=blocks(rows), replay_checked=original, rows=rows)

    results = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        tasks = [pool.submit(one, seed, mass) for seed, mass in product(SEEDS, MASSES)]
        for future in as_completed(tasks):
            run = future.result()
            results[run["seed"], run["mass"]] = run
            journal.store(dest / f'{run["seed"]}-{run["mass"]}.json', run)
            print(run["seed"], run["mass"], run["blocks"], flush=True)
    report = dict(binary=meta["binary"], journal=meta["journal_sha256"], **rank(results))
    journal.store(dest / "report.json", report)
    print(json.dumps(report))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    sweep(**vars(parser.parse_args()))
