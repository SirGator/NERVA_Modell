"""Matched worlds with identical early sensory histories and optional reinspection of a prior use."""

import argparse
from collections import defaultdict, Counter
from pathlib import Path
from statistics import fmean

from allocation.corpus import draw
from capability_lab.experiment import check, signature, save
from corroboration.evaluate import write
from .corpus import encode, alphabet, block
from .memory import POLICIES, word_id, job, read_after
from .train import fold_predictions


def examples(data, contexts):
    lines, _, truth = block(data, "train", True)
    early = fold_predictions(contexts, lines)
    names = alphabet(truth)
    counts = defaultdict(lambda: defaultdict(Counter))
    for q, c in zip(lines, early, strict=True):
        if c is None:
            continue
        for word, t in zip(q.terms, encode(q, truth[q.key][1], names), strict=True):
            counts[word][c][t] += 1
    chosen = []
    for w in sorted(counts, key=lambda s: draw(s, 14010)):
        best = []
        for c, h in counts[w].items():
            y = min(h, key=lambda t: (-h[t], t))
            if h[y] >= 2:
                best.append((-h[y], c, y))
        if len({r[2] for r in best}) >= 2:
            best.sort()
            _, a, u = best[0]
            _, b, v = next(row for row in best if row[2] != u)
            other = next(j for j in range(60) if j not in counts[w])
            chosen.append((w, a, u, b, v, other))
        if len(chosen) == 64:
            break
    chosen = chosen[: 2 * (len(chosen) // 2)]
    check(
        len(chosen) > 0 and len({word_id(r[0]) for r in chosen}) == len(chosen),
        "insufficient contrasts",
    )
    return chosen


def course(examples, seed, mirror, method):
    ordered = sorted(examples, key=lambda r: draw(r[0], seed))
    sample = {
        r[0] for r in sorted(examples, key=lambda r: draw(r[0], seed + 32))[: len(examples) // 2]
    }
    lessons = [(word_id(w), a, u) for w, a, u, b, v, _ in ordered]
    probes = []
    truth = []
    for i, (w, a, u, b, v, other) in enumerate(ordered):
        k = word_id(w)
        changes = i % 2 == mirror
        old = v if changes else u
        new = (k, b, v)
        lessons.append(new)
        if method == "ask" or (method == "random" and w in sample):
            lessons.append((k, a, old))
        elif method != "silent":
            lessons.append(new)
        probes.extend([(k, a), (k, b), (k, other)])
        truth.append((old, v, v if changes else None))
    return lessons, probes, truth


def metrics(truth, r):
    a, b, c = r["choices"][::3], r["choices"][1::3], r["choices"][2::3]
    rows = list(zip(a, b, c, truth, strict=True))
    return dict(
        old=sum(i == x for i, j, k, (x, y, z) in rows),
        new=sum(j == y for i, j, k, (x, y, z) in rows),
        third=sum(k == z for i, j, k, (x, y, z) in rows),
        both=sum(i == x and j == y for i, j, k, (x, y, z) in rows),
        retained=sum(i == x and j == y and z is None for i, j, k, (x, y, z) in rows),
        corrected=sum(i == x and j == y and z is not None for i, j, k, (x, y, z) in rows),
        missing=sum((i is None) + (j is None) for i, j, k, _ in rows),
        used=r["used"],
        **r["costs"],
    )


def run(binary, data, contexts, out):
    items = examples(data, contexts)
    n = len(items)
    sizes = sorted({n, n + 1, 5 * n // 4, 3 * n // 2, 3 * n // 2 + 1, 2 * n})
    rows = defaultdict(list)
    for seed in range(14011, 14043):
        tests = []
        paired = {}
        for mirror in (0, 1):
            for method in ("ask", "repeat", "random", "silent"):
                lessons, probes, truth = course(items, seed, mirror, method)
                if method in ("repeat", "silent"):
                    check(paired.setdefault(method, lessons) == lessons, "different prefix")
                for cap in sizes:
                    for policy in POLICIES:
                        label = f"{cap}/{policy}/{method}"
                        tests.append((label, job(policy, cap, lessons, probes), truth))
        reports = read_after(binary, [req for name, req, y in tests])
        previous = {}
        for (name, req, truth), r in zip(tests, reports, strict=True):
            check(len(r["before"]) == len(req["lessons"]), "lesson count")
            if name.endswith(("/repeat", "/silent")):
                check(previous.setdefault(name, r) == r, "oracle leakage")
            row = metrics(truth, r)
            check(
                row["retained"] + row["corrected"] == row["both"]
                and row["peak"] <= req["capacity"],
                "budget",
            )
            rows[name].append(row)
        if seed % 8 == 2:
            print("seed", seed, flush=True)
    stats = {}
    for name, r in rows.items():
        stats[name] = {}
        for key in r[0]:
            nums = [x[key] for x in r]
            stats[name][key] = [fmean(nums), min(nums), max(nums)]
    write(out / "revision.json", dict(n=n, sizes=sizes, pairs=signature(items), results=stats))
    save(out / "histories.json.gz", dict(examples=items, trials=rows))
    print("trials", n, len(stats), len(rows[next(iter(rows))]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "contexts", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
