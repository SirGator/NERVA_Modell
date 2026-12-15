"""Fresh crossed starts. Keep distinct from the original records."""

import argparse
import os
from itertools import product
from pathlib import Path

from .study import (
    BINARY,
    HERE,
    MEMORY_MIB,
    SIZES,
    TIMEOUT,
    check,
    checksum,
    host,
    lab,
    manifest,
    name,
)


def jobs():
    designs = {}
    for n, seed, family in product(SIZES, (86201, 86202), (8621, 8622)):
        for arm in ("base", "repeat") if n > 256 else ("base",):
            spec = {"n": n, "seed": seed, "family": family, "arm": arm}
            designs[name(spec)] = spec
    return designs


def run(root):
    folder = root / "fresh"
    folder.mkdir(exist_ok=False)
    host.ADDRESS_MIB = MEMORY_MIB
    os.nice(10)
    specs = jobs()
    config = manifest("fresh", specs)
    original = lab.load(root / "ladder/manifest.json.gz")
    check(config["binary"] == original["binary"], "different host")
    for f in (HERE / "ROBUSTNESS.md", Path(__file__)):
        config["sources"][f.name] = checksum(f)
    lab.save(folder / "manifest.json.gz", config)
    failures = {}
    for key, job in specs.items():
        check(checksum(BINARY) == config["binary"], "changed binary")
        try:
            result, cost = host.execute(job, TIMEOUT, binary=BINARY)
        except (OSError, ValueError, TypeError, RuntimeError) as err:
            result, cost = None, {"reason": "process", "error": repr(err)}
        if result is None:
            failures[key] = cost
            record = {"job": job, "data": None, "cost": cost}
        else:
            data = result["data"]
            cost.update(result["times"])
            record = {"job": job, "data": data, "cost": cost, "sha": lab.digest(data)}
        lab.save(folder / (key + ".json.gz"), record)
        print(key, cost, flush=True)
    lab.save(folder / "failures.json", failures)
    print("fresh", len(specs), "planned", len(failures), "failed or skipped", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    run(p.parse_args().raw)
