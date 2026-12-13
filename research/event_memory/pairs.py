"""Construct tests from disjoint answers, with two novel names and their exchange."""

from collections import defaultdict
from itertools import combinations
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load


def inputs(data, part):
    q = read(data / (part + "_inputs.json.gz"))
    check(signature(q) == load(data / "corpus.json")[part]["inputs"], "inputs changed")
    return q


def labels(data, part, name):
    tag = dict(locations="positions", targets="spans")[name]
    info = load(data / "corpus.json")[part]
    ann = read(data / (part + "_" + name + ".json.gz"))
    check(ann["digest"] == info["inputs"] and signature(ann[tag]) == info[tag], "labels changed")
    return ann[tag]


def disjoint(y, z):
    return y[1] <= z[0] or z[1] <= y[0]


def pairs(qs, pivots, targets):
    group = defaultdict(list)
    for i, (q, p) in enumerate(zip(qs, pivots, strict=True)):
        a, b = targets[i]
        if not a <= p < b:
            group[(q["group"], p)].append(i)
    for ids in group.values():
        choices = []
        for i, j in combinations(ids, 2):
            x, y = qs[i], qs[j]
            if x["question"].casefold() == y["question"].casefold() or x["tokens"] != y["tokens"]:
                continue
            if disjoint(targets[i], targets[j]):
                choices.append((i, j))
        if choices:

            def key(ij):
                return signature([20002, *sorted(qs[t]["key"] for t in ij)])

            i, j = min(choices, key=key)
            yield (i, j) if targets[i][0] < targets[j][0] else (j, i)


def replace(tokens, pivot, left, right, seed, swap):
    (a, b), (c, d) = left, right
    check(
        0 <= a < b <= c < d <= len(tokens) and not (a <= pivot < b or c <= pivot < d),
        "invalid exchange",
    )
    names = ["N" + signature([20003, seed, t])[:10] for t in (0, 1)]
    check(not set(names) & set(tokens) and len(set(names)) == 2, "name collision")
    if swap:
        names.reverse()
    extra = b - a - 1
    other = d - c - 1
    p = pivot - extra * (b <= pivot) - other * (d <= pivot)
    words = tokens[:a] + names[:1] + tokens[b:c] + names[1:] + tokens[d:]
    check(words[p] == tokens[pivot], "anchor moved")
    return words, p, [[a, a + 1], [c - extra, c - extra + 1]]


def variants(qs, pivots, targets, selection):
    out = []
    for i, j in selection:
        for swap in (False, True):
            tokens, p, spans = replace(
                qs[i]["tokens"], pivots[i], targets[i], targets[j], qs[i]["key"], swap
            )
            for k, span in zip((i, j), spans, strict=True):
                item = dict(qs[k], tokens=tokens, key=signature([qs[k]["key"], swap]))
                out.append((item, p, span))
    return out


def sample(data):
    q = inputs(data, "test")
    p = labels(data, "test", "locations")
    y = labels(data, "test", "targets")
    seen = set()
    ids = []
    for i in sorted(range(len(q)), key=lambda i: signature([20001, q[i]["key"]])):
        if q[i]["group"] in seen:
            continue
        ids.append(i)
        seen.add(q[i]["group"])
        if len(ids) == 96:
            break
    subset = []
    for i, j in sorted(pairs(q, p, y), key=lambda ij: signature([20004, q[ij[0]]["key"]])):
        if q[i]["group"] in seen:
            continue
        seen.add(q[i]["group"])
        subset.append((i, j))
        if len(subset) == 32:
            break
    check(len(ids) == 96 and len(subset) == 32, "incomplete sample")
    return [(q[i], p[i], y[i]) for i in ids + [v for pair in subset for v in pair]] + variants(
        q, p, y, subset
    )
