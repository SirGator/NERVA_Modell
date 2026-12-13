"""Open one text at a time until no later score can beat the current first winner."""
from math import floor, isfinite
from statistics import mean

from passage_memory import corpus as c
from . import corpus, search


def penalty(drive, scale):
    c.check(type(scale) is int and 0 <= scale <= 4096 and isfinite(drive), "invalid adjustment")
    return floor(scale * (1 - max(-1., min(1., drive))) / 2)


def validate(rank, question, size):
    ids, values = rank["order"], rank["coarse"]
    n = min(size, search.LIMIT + 1)
    c.check(rank["query"] == c.digest(question), "query mismatch")
    c.check(n > 0 and len(ids) == len(set(ids)) == len(values) == n, "bad list length")
    c.check(all(type(i) is int and 0 <= i < size for i in ids), "bad source")
    c.check(all(type(v) is int and 0 <= v <= 4096 for v in values), "bad upper bound")
    c.check(ids == sorted(ids, key=lambda i: (-values[ids.index(i)], i)), "unstable ranking")
    c.check(set(rank["views"]) == set(search.VIEWS), "missing view")
    for view in rank["views"].values():
        c.check(len(set(view)) == len(view) == min(size, search.LIMIT) and
                all(type(i) is int and 0 <= i < size for i in view), "bad view")


def dataset(data, index, split):
    part = "mixed" if split in ("test", "xquad") else split
    texts = corpus.read(data / (part + "-bank.json"))
    hashes = [c.digest(t) for t in texts]
    c.check(hashes == sorted(set(hashes)) == corpus.read(index / (part + "-hashes.json")),
            "wrong search bank")
    questions = corpus.read(data / (split + "-questions.json"))
    ranks = corpus.read(index / (split + "-ranking.json"))
    for q, r in zip(questions, ranks, strict=True):
        validate(r, q, len(texts))
    return texts, questions, ranks


def check_rows(texts, pairs, rows):
    for (_, i), row in zip(pairs, rows, strict=True):
        a, b = row["start"], row["end"]
        c.check(i == row["address"] and 0 <= a < b <= len(texts[i]) and
                texts[i][a:b] == row["answer"], "invalid quote")


def choose(rank, rows, scale):
    """Stop as soon as the *next* upper bound is low enough, even on a tie."""
    best = None
    for i, row in enumerate(rows):
        c.check(i < search.LIMIT and row["address"] == rank["order"][i], "wrong order")
        value = rank["coarse"][i] - penalty(row["drive"], scale)
        if best is None or value > best:
            winner, best = i, value
        certain = i+1 == len(rank["order"]) or best >= rank["coarse"][i+1]
        if certain or i+1 == search.LIMIT:
            return dict(winner=winner, value=best, certified=certain, opened=i+1)
    return None


def active(net, questions, ranks, gate, scale):
    c.check(len(questions) == len(ranks), "incomplete ranking")
    initial = net.count
    outstanding = list(range(len(ranks)))
    opened = [[] for _ in ranks]
    for depth in range(search.LIMIT):
        if not outstanding:
            break
        pairs = [(questions[j], ranks[j]["order"][depth]) for j in outstanding]
        rows = net.batch(pairs, gate)
        check_rows(net.texts, pairs, rows)
        pending = []
        for j, row in zip(outstanding, rows, strict=True):
            opened[j].append(row)
            if choose(ranks[j], opened[j], scale) is None:
                pending.append(j)
        outstanding = pending
    c.check(not outstanding and net.count - initial == sum(map(len, opened)), "read count")
    return opened


def full(net, questions, ranks, gate):
    width = min(len(net.texts), search.LIMIT)
    pairs = [(q, i) for q, r in zip(questions, ranks, strict=True) for i in r["order"][:width]]
    initial = net.count
    rows = net.batch(pairs, gate)
    check_rows(net.texts, pairs, rows)
    c.check(net.count - initial == len(pairs) == width*len(questions), "incomplete control")
    return [rows[i:i+width] for i in range(0, len(rows), width)]


def audit(rank, rows, scale, live=None):
    """Independently maximize all available scores, check first valid stopping point."""
    result = choose(rank, rows, scale)
    n = min(search.LIMIT, len(rank["order"]))
    c.check(len(rows) == n and result is not None, "missing control")
    if live is not None:
        c.check(live == rows[:result["opened"]], "different live readings")
    scores = []
    for i, row in enumerate(rows):
        c.check(rank["order"][i] == row["address"], "wrong source")
        deduction = penalty(row["drive"], scale)
        c.check(0 <= deduction <= scale, "invalid penalty")
        scores.append((rank["coarse"][i]-deduction, -i))
    value, neg = max(scores)
    first = next((j for j in range(1, n+1)
                  if all(b <= max(scores[:j])[0] for b in rank["coarse"][j:])), None)
    c.check(result == dict(winner=-neg, value=value, opened=first or n, certified=first is not None),
            "different winner or stopping point")
    return result


def costs(decisions, full_count):
    counts = [d["opened"] for d in decisions]
    return dict(certified=sum(d["certified"] for d in decisions), opened=sum(counts),
                mean=mean(counts), saved=1-sum(counts)/full_count, full=full_count,
                histogram=[counts.count(k) for k in range(1, search.LIMIT+1)])
