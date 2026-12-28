"""Cross acquisition, refinement and test order on identical sensory graphs."""
import argparse
from collections import Counter
import subprocess
from itertools import product
from pathlib import Path
from statistics import mean

from audit import require, rows
from local import HERE, MODEL, CYCLE, collect, layout, resources, score

SEEDS = range(15281, 15311)
ARMS = tuple("".join(a) for a in product("01", repeat=3))


def replay(path):
    old_rows = {}
    for series, condition in (("development", "centered-10-16"), ("confirmation", "local")):
        old = HERE / "refinement" / series / "results.tsv"
        for r in rows(old):
            if r["arm"] == condition:
                old_rows[r["seed"], r["swap"], r["index"]] = dict(r, arm="000" if series == "development" else "111")
    require(len(old_rows) == 30 * 4 * 48, "missing historical data")
    for r in rows(path / "results.tsv"):
        key = r["seed"], r["swap"], r["index"]
        if r["arm"] == ("000" if int(r["seed"]) <= 15290 else "111"):
            require(old_rows.pop(key, None) == r, "failed to replay an archived observation")
    require(not old_rows, "incomplete replay")


def report(path):
    _, edges = layout(path, SEEDS, ARMS)
    weights = {}
    for r in rows(path / "edges.tsv"):
        seed, j, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        require(edges[k] == edges[seed, j, arm[0] + "00"], "growth differs after fork")
        require(r["cycles"] == "16" and r["cancelled"] == "0", "incorrect timing")
        require(weights.setdefault((seed, j, arm[:2]), r["weights"]) == r["weights"],
                "different initial test weights")
    replay(path)
    cycles = {arm: CYCLE if arm[2] == "0" else CYCLE[::-1] for arm in ARMS}
    result, _ = score(path, SEEDS, ARMS, cycles, dict.fromkeys(ARMS, 16))
    for arm, (totals, data) in result.items():
        first = sum(data[s][1] for s in SEEDS[:10])
        rest = sum(data[s][1] for s in SEEDS[10:])
        print(arm, "points full singles", *totals, "full in original cohorts", first, rest)
    for i, stage in enumerate(("acquire", "refine", "test")):
        def avg(bit, seed):
            return mean(result[arm][1][seed][1] for arm in ARMS if arm[i] == bit)
        differences = [avg("1", s) - avg("0", s) for s in SEEDS]
        print(stage, "reverse - forward", sum(differences), "mean delta", round(mean(differences), 3),
              "wins/ties/losses", sum(x > 0 for x in differences), differences.count(0),
              sum(x < 0 for x in differences))
    grouped = [(mean(result[arm][1][s][1] for arm in ARMS), s) for s in SEEDS]
    print("extremes", min(grouped), max(grouped))
    print("cohort means", *(round(mean(x for x, _ in cohort), 3) for cohort in (grouped[:10], grouped[10:])))
    missing = Counter()
    failures = Counter()
    for r in rows(path / "results.tsv"):
        seed = int(r["seed"])
        target = (int(r["class"]) + int(r["swap"])) % 4
        if int(r["spikes" + str(target)]) == 0:
            missing[seed, target] += 1
        values = [float(r["out" + str(i)]) for i in range(4)]
        if (values[target] != max(values) or values.count(values[target]) > 1
                or int(r["spikes" + str(target)]) == 0):
            failures[seed, target] += 1
    print("silent correct cell / total failures", sum(missing.values()), sum(failures.values()))
    for _, seed in (min(grouped), max(grouped)):
        print(seed, "target silent among 384 trials", [missing[seed, i] for i in range(4)])
    resources(path, SEEDS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_order")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, SEEDS, lambda seed: ["--four", "--local", "refinement", "order", str(seed)],
                args.jobs)
    report(args.run or args.report)


if __name__ == "__main__":
    main()
