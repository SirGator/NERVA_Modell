"""Cross-check every response with reversed probing and the initial hidden states."""

import argparse
import json
from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from .experiment import check, read, dump
from .hierarchy import SEEDS, MODES, TASKS, protocol


def compare(binary, folder, prior, out):
    def one(seed):
        old = read(prior / f"{seed}.json.gz")
        new = read(folder / f"{seed}.json.gz")
        data = []
        keys = []
        for m, t in product(MODES, TASKS):
            cfg = protocol(seed, m, t)
            cfg["probes"].reverse()
            keys.append(m + "-" + t)
            data.append(dump(cfg) + b"\n")
        result = subprocess.run(
            [binary.resolve(), "hierarchy"],
            input=b"".join(data),
            stdout=subprocess.PIPE,
            check=True,
        )
        changed = 0
        count = 0
        for key, row in zip(keys, result.stdout.splitlines(), strict=True):
            flip = json.loads(row)
            exact = new[key]["response"]
            previous = old[key]["response"]
            check(previous["before"] == exact["before"], "different pre-exposure")
            for now, before, later in zip(
                exact["states"], previous["states"], flip["states"], strict=True
            ):
                for f in ("active", "volts"):
                    later[f].reverse()
                check(
                    now["inner"] == before["inner"] and now["active"] == before["active"],
                    "different plasticity",
                )
                changed += sum(a != b for a, b in zip(now["volts"], before["volts"], strict=True))
                count += len(now["volts"])
            check(flip == exact, "order-dependent probe")
        return [count, changed]

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(one, SEEDS))
    report = dict(
        same_reverse=sum(r[0] for r in rows), changed_voltage_vectors=sum(r[1] for r in rows)
    )
    with out.open("xb") as f:
        f.write(dump(report) + b"\n")
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "folder", "prior", "out"):
        p.add_argument(name, type=Path)
    compare(**vars(p.parse_args()))
