"""Fixed-answer table and independent span search, with paired interventions."""

import argparse
from collections import Counter, defaultdict
from itertools import combinations, permutations
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from response_memory.verify import scaled
from .course import MODES
from .network import predicted
from .pairs import inputs, labels, pairs, disjoint, variants
from .reader import selected

SCALE = 1 << 149


def triples(qs, pivots, targets):
    group = defaultdict(list)
    for i, (q, p) in enumerate(zip(qs, pivots, strict=True)):
        a, b = targets[i]
        if not a <= p < b:
            group[(tuple(q["tokens"]), p)].append(i)
    for ids in group.values():
        allowed = []
        for triple in combinations(ids, 3):
            if len({qs[i]["question"].casefold() for i in triple}) < 3:
                continue
            if all(disjoint(targets[i], targets[j]) for i, j in combinations(triple, 2)):
                allowed.append(triple)
        if allowed:
            yield min(allowed, key=lambda t: signature([20005, *sorted(qs[i]["key"] for i in t)]))


def score(row, target):
    a, b = target
    return 2 * row[a][0] + 2 * row[b - 1][1] + sum(v[2] for v in row[a:b])


def currents(r):
    row = [[scaled(v) for v in triple] for triple in r["volts"]]
    high = None
    prefix = 0
    best = None
    chosen = None
    for j, (left, right, inside) in enumerate(row):
        v = 2 * left - prefix
        if best is None or v > best:
            best = v
            first = j
        prefix += inside
        total = best + prefix + 2 * right
        if high is None or total > high:
            high = total
            chosen = [first, j + 1]
    check(chosen == r["span"], "floating point choice changed")
    return row


def advantages(table):
    n = len(table)
    return [
        (sum(table[i][i] - table[i][p[i]] for i in range(n)), sum(i != p[i] for i in range(n)))
        for p in permutations(range(n))
        if any(i != p[i] for i in range(n))
    ]


def metrics(records, name, n):
    result = Counter()
    for rec in records:
        if len(rec["ids"]) != n:
            continue
        row = rec[name]
        result["n"] += 1
        gaps = advantages(row["table"])
        weakest = min(d for d, m in gaps)
        result["strict"] += weakest > 0
        result["tie"] += weakest == 0
        result["lose"] += weakest < 0
        result["free"] += row["free"]
        result["all_pairs"] += all(d > 0 for d, m in gaps if m == 2)
        result["cycle_tie"] += weakest == 0 and all(d > 0 for d, m in gaps if m == 2)
        result["cycle_win"] += weakest < 0 and all(d > 0 for d, m in gaps if m == 2)
        for k in (1, 5, 10):
            result[f"safe_{k}"] += all(100 * d > 2 * m * k * SCALE for d, m in gaps)
    return dict(result)


def table_trial(reader, folder, x, y, part, sets, p, auto, c):
    ids = sorted({i for group in sets for i in group})
    cases = [x[i] for i in ids]
    index = {j: i for i, j in enumerate(ids)}
    base = read(folder / (part + "_answers.json.gz"))
    records = [dict(ids=list(g)) for g in sets]
    for name, locations in (("auto", auto), ("given", p)):
        positions = [locations[i] for i in ids]
        gates = [c[i] for i in ids]
        replies = reader.query(cases, positions, gates, True)
        volts = []
        for i, r in zip(ids, replies, strict=True):
            check(
                r["span"] == base[name][i]["span"] and r["gap"] == base[name][i]["gap"],
                "changed free result",
            )
            volts.append(currents(r))
        for row in records:
            candidates = row["ids"]
            table = [[score(volts[index[i]], y[j]) for j in candidates] for i in candidates]
            free = all(replies[index[i]]["span"] == y[i] for i in candidates)
            row[name] = dict(table=table, free=free)
            if name == "given" and len({c[i] for i in candidates}) == 1:
                check(not free and all(t == table[0] for t in table), "same gate")
        del volts, replies
    return records


def collect(reader, folder, loc, data, part, out):
    x = inputs(data, part)
    y = labels(data, part, "targets")
    p = labels(data, part, "locations")
    auto = predicted(loc, part, x)
    c, _ = reader.route(x)
    duos = list(pairs(x, p, y))
    sets = duos + list(triples(x, p, y))
    print(part, len(duos), len(sets), flush=True)
    records = table_trial(reader, folder, x, y, part, sets, p, auto, c)
    save(out / (part + "_scores.json.gz"), records)
    with (out / (part + "_tables.txt")).open("x", encoding="ascii") as f:
        for i, r in enumerate(records):
            for m, name in enumerate(("auto", "given")):
                print(
                    i,
                    m,
                    len(r["ids"]),
                    int(r[name]["free"]),
                    *(a for z in r[name]["table"] for a in z),
                    file=f,
                )
    result = {
        name: {str(k): metrics(records, name, k) for k in (2, 3)} for name in ("auto", "given")
    }
    print(part, result, flush=True)
    return result


def perturb(reader, folder, data, part, out):
    x = inputs(data, part)
    y = labels(data, part, "targets")
    p = labels(data, part, "locations")
    c, _ = reader.route(x)
    duos = list(pairs(x, p, y))
    changed = variants(x, p, y, duos)
    events, hints, truth = map(list, zip(*changed, strict=True))
    for q, _, t in changed:
        check(len(q["tokens"][t[0] : t[1]]) == 1, "wrong replacement")
    mutations = {}
    for name, positions in (("auto", None), ("given", hints)):
        results = []
        for start in range(0, len(events), 12000):
            chunk = events[start : start + 12000]
            rows = reader.query(
                chunk, None if positions is None else positions[start : start + len(chunk)]
            )
            results.extend(r["span"] for r in rows)
        mutations[name] = results
    base = read(folder / (part + "_answers.json.gz"))
    swapped = []
    for i, j in duos:
        swapped.extend([base["given"][j]["span"], base["given"][i]["span"]])
    # Swapping the group with location fixed is equivalent to swapping the responses.
    ids = [v for g in duos for v in g]
    pred = reader.query(
        [x[i] for i in ids], [p[i] for i in ids], [c[ids[t ^ 1]] for t in range(len(ids))]
    )
    check([r["span"] for r in pred] == swapped, "unexpected flow after gate swap")
    result = dict(
        n=len(duos),
        swapped=sum([y[i], y[j]] == swapped[2 * k : 2 * k + 2] for k, (i, j) in enumerate(duos)),
    )
    for mode, guesses in mutations.items():
        stats = Counter()
        for k, (i, j) in enumerate(duos):
            left = 4 * k
            original = all(base[mode][v]["span"] == y[v] for v in (i, j))
            a = guesses[left : left + 2] == truth[left : left + 2]
            b = guesses[left + 2 : left + 4] == truth[left + 2 : left + 4]
            stats.update(
                original=int(original),
                names=int(a),
                exchanged=int(b),
                four=int(a and b),
                all=int(a and b and original),
            )
        result[mode] = dict(stats)
    save(
        out / (part + "_exchanges.json.gz"),
        dict(digest=signature(events), mutations=mutations, swapped=swapped),
    )
    print(part, result, flush=True)
    return result


def run(binary, data, groups, loc, policy, out, models, fn):
    reader, folder = selected(binary, loc, groups, policy, models)
    report = {}
    for part in ("test", "gs"):
        if fn == "table":
            report[part] = collect(reader, folder, loc, data, part, out)
        else:
            report[part] = perturb(reader, folder, data, part, out)
    write(out / (fn + ".json"), report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fn", choices=("table", "exchange"))
    for name in ("binary", "data", "groups", "loc", "policy", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("models", type=Path, nargs=len(MODES))
    run(**vars(p.parse_args()))
