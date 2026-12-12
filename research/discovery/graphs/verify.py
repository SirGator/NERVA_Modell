"""Frozen transfer only. References use an independent graph traversal."""
from collections import Counter
from contextlib import contextmanager
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys

from .frozen.task_000.solution import solve as links
from .frozen.task_001.solution import solve as forward
from .frozen.task_002.solution import solve as backward
from .imports import plan

HERE = Path(__file__).parent


def paths(data):
    adjacent = {v: [] for v in data["nodes"]}
    for a, b in data["edges"]:
        adjacent[a].append(b)
    result = {}
    for start in adjacent:
        visited = set()
        todo = adjacent[start].copy()
        while todo:
            v = todo.pop()
            if v not in visited:
                visited.add(v)
                todo.extend(adjacent[v])
        result[start] = visited
    return result


def visits(index, x, y):
    return x == y or y in index[x]


def expected(index, left, right):
    return sorted(v for v in index if any(visits(index, x, v) for x in left)
                  and any(visits(index, v, y) for y in right))


@contextmanager
def application(folder):
    with subprocess.Popen([sys.executable, "-B", "-S", "build.py"], cwd=folder, text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        def run(data):
            print(json.dumps(data, ensure_ascii=False), file=proc.stdin, flush=True)
            return json.loads(proc.stdout.readline())

        try:
            yield run
        finally:
            proc.stdin.close()
        if proc.wait(timeout=15):
            raise RuntimeError("planner failed")


def score(run_old, run_new, data, index, counters):
    roots = sorted(set(index) - {b for _, b in data["edges"]})
    target = expected(index, data["left"], data["right"])
    before, after = run_old(data), run_new(data)
    if before["roots"] != roots or after["roots"] != roots:
        raise RuntimeError("unexpected change outside the repaired function")
    counters["queries"] += 1
    counters["nonempty"] += bool(target)
    counters["before"] += before["rebuild"] == target
    counters["after"] += after["rebuild"] == target
    counters["regressions"] += before["rebuild"] == target != after["rebuild"]
    return before["rebuild"], after["rebuild"], target


def check_modules(data, index, counts, *, check_pairs=True):
    if check_pairs:
        counts["pair_queries"] += 1
        counts["pairs"] += links(data) == sorted((x, y) for x in index for y in index[x])
    counts["set_queries"] += 1
    counts["forward"] += forward(data) == sorted(
        v for v in index if any(visits(index, x, v) for x in data["left"]))
    counts["backward"] += backward(data) == sorted(
        v for v in index if any(visits(index, v, x) for x in data["right"]))


def subsets(xs):
    for bits in product([False, True], repeat=len(xs)):
        yield [v for bit, v in zip(bits, xs, strict=True) if bit]


def exhaustive(old, new):
    rows = Counter()
    nodes = ["λ", "a.b", "7"]
    sets = list(subsets(nodes))
    for edges in subsets(list(product(nodes, repeat=2))):
        data = dict(nodes=nodes, edges=list(map(list, edges)))
        index = paths(data)
        for i, side in enumerate(sets):
            check_modules(dict(data, left=side, right=side), index, rows, check_pairs=i == 0)
        for left, right in product(sets, repeat=2):
            score(old, new, dict(data, left=left, right=right), index, rows)
    return rows


def larger(old, new):
    rng = random.Random(20261212)
    rows = Counter()
    for trial in range(256):
        count = (8, 16, 32, 64)[trial % 4]
        nodes = [f"pkg/{trial}-{i} ä" for i in range(count)]
        mode = trial // 4 % 4
        if mode in (0, 1):
            edges = list(zip(nodes, nodes[1:]))
            if mode == 1:
                edges.append((nodes[-1], nodes[0]))
            left, right = nodes[:1], nodes[-1:]
        else:
            edges = [(x, y) for i, x in enumerate(nodes) for j, y in enumerate(nodes)
                     if (mode == 3 or i < j) and rng.random() < 2 / count]
            left = rng.sample(nodes, rng.randrange(1, count // 2 + 1))
            right = rng.sample(nodes, rng.randrange(1, count // 2 + 1))
        data = dict(nodes=nodes, edges=list(map(list, edges)), left=left, right=right)
        index = paths(data)
        for version in range(2):
            if version:
                data["edges"].extend(data["edges"][:3])
                for items in data.values():
                    rng.shuffle(items)
            check_modules(data, index, rows)
            score(old, new, data, index, rows)
    return rows


def real(old, new):
    snapshot = json.loads((HERE / "lean.json").read_text())
    data = plan(snapshot, [], [])
    index = paths(data)
    roots = sorted(set(index) - {b for _, b in data["edges"]})
    results = dict(nodes=len(index), edges=len(data["edges"]), roots=len(roots), commit=snapshot["commit"])
    for group, targets in (("research", ["Research"]), ("all_roots", roots)):
        rows = Counter()
        for module in data["nodes"]:
            sample = dict(data, left=targets, right=[module])
            before, after, required = score(old, new, sample, index, rows)
            if group == "research" and module == "NERVA.Core.Basic":
                results["example"] = dict(targets=targets, changed=[module], before=before,
                                          after=after, expected=required)
        results[group] = rows
    return results


def evaluate():
    with application(HERE / "fixture") as old, application(HERE / "repaired/project") as new:
        empty = dict(nodes=[], left=[], right=[], edges=[])
        counts = Counter()
        check_modules(empty, {}, counts)
        score(old, new, empty, {}, counts)
        return dict(empty=counts, small=exhaustive(old, new), larger=larger(old, new),
                    imports=real(old, new))


if __name__ == "__main__":
    print(json.dumps(evaluate(), sort_keys=True, indent=2))
