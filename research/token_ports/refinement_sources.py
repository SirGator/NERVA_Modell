"""Reconstruct the interventions from all eligible sources and their training rates."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from math import isfinite
from pathlib import Path
from statistics import mean
import subprocess

from audit import require, rows
from local import HERE, MODEL, CYCLE, layout, score, resources, collect
from refinement_maturation import lights

TEST = range(15461, 15481)
COMPLEMENTARY = range(15541, 15561)
SINGLES = "fixed", "block-e", "block-i", "block-in", "block-out"
DRAWS = "replace-i", "replace-in", "replace-out", "replace-e", "matched", "shuffle"
ARMS = {a: (a, 0) for a in SINGLES}
ARMS.update({f"{a}-{i}": (a, i) for a, i in product(DRAWS, range(4))})
MASK = (1 << 64) - 1


def splitmix(state):
    while True:
        state = (state + 0x9e3779b97f4a7c15) & MASK
        z = ((state ^ (state >> 30)) * 0xbf58476d1ce4e5b9) & MASK
        z = ((z ^ (z >> 27)) * 0x94d049bb133111eb) & MASK
        yield z ^ (z >> 31)


def candidates(r, ports, contact):
    cells = {}
    for value in r["activity"].split(","):
        i, sign, x = value.split(":")
        require(int(i) not in cells and sign in ("E", "I") and isfinite(float(x))
                and float(x) >= 0, "source measurement")
        cells[int(i)] = (sign, float(x))
    pools = {}
    for j, field in zip(ports, r["pool"].split("|"), strict=True):
        ids = list(map(int, field.split(",")))
        require(len(set(ids)) == len(ids) and all(i in cells and i not in ports for i in ids),
                "bad replacement pool")
        pools[j] = ids
    for i, j, sign in contact:
        require(cells[i][0] == sign and i not in pools[j], "unavailable edge in pool")
    return cells, pools


def reconstruct(seed, swap, arm, ports, original, weights, cells, pools):
    name, draw = ARMS[arm]
    numbers = splitmix(seed ^ (swap << 32) ^ (draw << 48))
    sign = "E" if name.endswith("-e") else "I"
    idx = {i: k for k, i in enumerate(cells)}
    edges, w, disabled, shifts = list(original), list(weights), [], []
    for j in ports:
        if (name == "fixed" or (name.endswith("-in") and j not in ports[:4])
                or (name.endswith("-out") and j not in ports[4:])):
            continue
        indices = [k for k, (_, dest, p) in enumerate(edges) if dest == j and sign == p]
        if name == "shuffle":
            for k in range(len(indices)-1, 0, -1):
                a, b = indices[k], indices[next(numbers) % (k + 1)]
                w[a], w[b] = w[b], w[a]
            continue
        if name == "matched":
            indices.sort(key=lambda i: -w[i])
        pool = [i for i in pools[j] if cells[i][0] == sign]
        for k in indices:
            disabled.append(k)
            if name.startswith("block-"):
                continue
            x = cells[original[k][0]][1]
            if name == "matched":
                pool.sort(key=lambda i: (abs(cells[i][1] - x), idx[i]))
            n = min(len(pool), 5) if name == "matched" else len(pool)
            which = next(numbers) % n
            new = pool[which]
            pool[which] = pool[-1]
            pool.pop()
            shifts.append((x, cells[new][1], abs(cells[new][1]-x)))
            edges[k] = (new, j, sign)
    return edges, w, disabled, shifts


def validate(path, seeds, cycles):
    ports, edges = layout(path, seeds, ARMS)
    shifts = defaultdict(list)
    reference = {}
    for r in rows(path / "edges.tsv"):
        s, d, arm = k = int(r["seed"]), int(r["swap"]), r["arm"]
        require(int(r["cycles"]) == cycles and int(r["cancelled"]) == 0, "timeline")
        weights = list(map(float, r["weights"].split(",")))
        blocked = list(map(int, r["blocked"].split(","))) if r["blocked"] else []
        if arm == "fixed":
            sums = Counter()
            for (_, j, _), v in zip(edges[k], weights, strict=True):
                require(0 <= v <= .25, "weight cap")
                sums[j] += v
            require(max(sums.values()) <= 1.500001, "budget exceeded")
            reference[s, d] = (edges[k], weights, *candidates(r, ports[s], edges[k]))
        else:
            require(not (r["activity"] or r["pool"]), "new measurements after training")
        want, w, off, distances = reconstruct(s, d, arm, ports[s], *reference[s, d])
        require((edges[k], weights, blocked) == (want, w, off), f"wrong intervention {k}")
        shifts[ARMS[arm][0]].extend(distances)
    for name in DRAWS[:-1]:
        means = [round(mean(v), 6) for v in zip(*shifts[name])]
        print("rates", name, len(shifts[name]), *means)


def report(path, seeds=TEST, cycles=32):
    validate(path, seeds, cycles)
    result, _ = score(path, seeds, ARMS, CYCLE[::-1], dict.fromkeys(ARMS, cycles))
    _, missing, other = lights(path)
    reference, per_graph = result["fixed"]
    print("arm points full singles missing extra gain wins passes")
    for name in SINGLES + DRAWS:
        arms = [arm for arm, (base, _) in ARMS.items() if base == name]
        stats = [mean(values) for values in zip(*(result[a][0] for a in arms))]
        gap = reference[0] - stats[0]
        wins = sum(per_graph[s][0] > mean(result[a][1][s][0] for a in arms) for s in seeds)
        spikes = [mean(x[a, 190] + x[a, 235] for a in arms) for x in (missing, other)]
        print(name, *stats, *spikes, gap, wins, gap >= 48 and wins >= 14 and reference[2] >= stats[2])
    if seeds == COMPLEMENTARY:
        print("quality", reference[1] >= 672)
    resources(path, seeds)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--residual", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    seeds, cycles, extra, archive = ((COMPLEMENTARY, 16, ["residual"], "refinement_residual_sources")
                                      if args.residual else (TEST, 32, [], "refinement_sources"))
    if args.run:
        subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                       cwd=MODEL, check=True)
        collect(args.run, seeds, lambda seed: [
            "--four", "--local", "refinement", "sources", *extra, str(seed)], args.jobs)
    report(args.run or args.report or HERE / archive, seeds, cycles)


if __name__ == "__main__":
    main()
