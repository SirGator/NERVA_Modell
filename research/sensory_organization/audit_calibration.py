"""Replay both local rules on the pilot and verify the exact full execution after inference."""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from .calibration import TIMINGS, sample
from .trials import build, read, run


def replay(binary, data, jobs):
    tasks = []
    for block, seed in zip(data, range(29900, 29906), strict=True):
        if block["seed"] != seed:
            raise ValueError("unexpected pilot")
        cases = {q["description"]["name"]: q for q in block["trials"]}
        for t, mode, order in product(TIMINGS, ("onset", "pair"), ("ab", "ba")):
            row = cases[f"{t}-{mode}-{order}"]
            for w, record in enumerate(row["records"]):
                spec = row["description"]["spec"].copy()
                contacts = spec.pop("intervention")["contacts"]
                spec["calibration"] = {"parts": [2, 3], "inputs": sample(seed), "rule": mode}
                tasks.append((build(seed, w, spec), contacts, record["response"]))

    def compare(trial):
        request, contacts, expected = trial
        actual = run(binary, request)["response"]
        if actual.pop("calibrated") != contacts or actual != expected:
            raise ValueError("different inferred contacts, practice records or motor responses")
        return 1

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return sum(pool.map(compare, tasks))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", required=True, type=Path)
    p.add_argument("--jobs", default=4, type=int)
    args = p.parse_args()
    print("exact native replays", replay(args.binary, read(args.archive), args.jobs))
