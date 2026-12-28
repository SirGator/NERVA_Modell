"""Audit each old contact and match the retained mass by receiver and sign."""
from collections import defaultdict
from itertools import product
from math import isclose
from pathlib import Path
import argparse
import subprocess

from audit import require, rows
from local import DEV, CONTROLS, HERE, MODEL, CYCLE, layout, score, resources, compare, collect

FRESH = range(15261, 15281)
GRID = tuple(a+"-"+b for a, b in product(("out", "all"), ("half", "one", "two")))


def trial(root, dev, choice, jobs):
    series = "development" if dev else "confirmation"
    extra = [] if dev else [choice]
    collect(root / series, DEV if dev else FRESH, lambda seed: [
        "--four", "--local", "retention", series, str(seed), *extra], jobs)


def old_contacts(row):
    result = {}
    for entry in row["prior"].split(","):
        sid, link, sign, old, r, new = entry.split(":")
        src, dst = map(int, link.split(">"))
        key = int(sid), src, dst, sign
        old, r, new = map(float, (old, r, new))
        require(sign in ("E", "I") and key not in result and 0 <= r <= 1
                and 0 <= new <= old+1e-7, "invalid signed weight or support")
        result[key] = (old, r, new)
    return result


def verify_weight(data, ports, arm, choice):
    name = arm if arm in GRID else choice
    scope, power = (name or "all-one").split("-")
    groups = defaultdict(list)
    for (_, src, dst, p), (old, r, new) in data.items():
        require(dst in ports, "adjusted a non-port target")
        factor = r**{"half": .5, "one": 1, "two": 2}[power]
        if arm == "zero":
            factor = 0
        if arm == "unchanged" or (scope == "out" and dst not in ports[4:]):
            factor = 1
        groups[dst, p].append((old, factor*old, new))
    for group in groups.values():
        original, target, actual = map(sum, zip(*group))
        require(abs(target-actual) < 1e-5, "different total weight")
        for old, wanted, measured in group:
            if arm == "uniform":
                wanted = old*target/original if original else 0
            require(isclose(measured, wanted, abs_tol=1e-7, rel_tol=2e-7), "wrong weight")


def report(root, choice=None):
    dev = choice is None
    path = root / ("development" if dev else "confirmation")
    seeds = DEV if dev else FRESH
    arms = ("unchanged", "zero", *GRID) if dev else ("unchanged", "uniform", "zero", *CONTROLS)
    ports, edges = layout(path, seeds, arms)
    priors, outcomes = {}, {}
    for r in rows(path / "edges.tsv"):
        seed, swap, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        data = old_contacts(r)
        verify_weight(data, ports[seed], arm, choice)
        require(priors.setdefault(seed, {k: v[0] for k, v in data.items()})
                == {k: v[0] for k, v in data.items()}, "starting weights changed")
        if arm != "independent":
            evidence = {k: v[1] for k, v in data.items()}
            require(outcomes.setdefault((seed, swap), evidence) == evidence, "different local statistics")
        if arm not in ("independent", "base", "random"):
            require(edges[k] == edges[seed, swap, "unchanged"], "new contacts changed")
    result, _ = score(path, seeds, arms, CYCLE if dev else CYCLE[::-1])
    for arm in arms:
        print(arm, *result[arm][0])
    resources(path, seeds)
    if dev:
        old = [dict(r, arm="unchanged") for r in rows(HERE / "local/development/results.tsv")
               if r["arm"] == "centered"]
        require(old == [r for r in rows(path / "results.tsv") if r["arm"] == "unchanged"],
                "the reference did not replay")
        best = max(GRID, key=lambda a: result[a][0])
        print("selected", best, flush=True)
        return best
    compare(result, "local", "unchanged")
    local, uniform = (result[a] for a in ("local", "uniform"))
    gain = local[0][0]-uniform[0][0]
    wins = sum(local[1][seed][0] > uniform[1][seed][0] for seed in seeds)
    print("specific selection", gain, wins, gain >= 48 and wins >= 14)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "retention")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    root = args.run or args.report
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        trial(root, True, None, args.jobs)
    best = report(root)
    if args.run:
        trial(root, False, best, args.jobs)
    report(root, best)


if __name__ == "__main__":
    main()
