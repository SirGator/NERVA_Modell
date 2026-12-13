"""Exact integer thresholds on stored binary32 currents."""

from collections import defaultdict
from capability_lab.experiment import check
from response_memory.verify import scaled
from .course import RANKERS


def advantage(row):
    best = max(range(len(row)), key=row.__getitem__)
    return scaled(row[best]) - scaled(row[0]), best


def switch(row, boundary):
    d, best = advantage(row)
    return best if d > boundary else 0


def rule(scores, name, boundary):
    if name == "first":
        return [0] * len(scores["order"])
    return [switch(r, boundary) for r in scores[name]]


def choose_one(rows, targets):
    # For any real, nonnegative threshold there is an observed gap (or zero)
    # inducing the same choices. Process equal gaps as an indivisible block.
    moves = defaultdict(list)
    hits = 0
    switches = 0
    for row, t in zip(rows, targets, strict=True):
        d, j = advantage(row)
        hits += j in t
        if d > 0:
            switches += 1
            moves[d].append(int(0 in t) - int(j in t))
    direct = dict(boundary=0, hits=hits, switches=switches)
    best = direct
    for d, updates in sorted(moves.items()):
        switches -= len(updates)
        hits += sum(updates)
        if (hits, -switches) > (best["hits"], -best["switches"]):
            best = dict(boundary=d, hits=hits, switches=switches)
    check(switches == 0 and hits == sum(0 in t for t in targets), "bad sweep")
    return dict(direct=direct, selected=best)


def choose(scores, targets):
    baseline = dict(boundary=0, hits=sum(0 in t for t in targets), switches=0)
    stats = dict(first=dict(direct=baseline, selected=baseline))
    for k in RANKERS:
        stats[k] = choose_one(scores[k], targets)
    name = max(
        ("first", *RANKERS),
        key=lambda k: (stats[k]["selected"]["hits"], -stats[k]["selected"]["switches"]),
    )
    return dict(choice=name, boundary=stats[name]["selected"]["boundary"], stats=stats)


def evidence(row):
    no, yes = row
    return scaled(yes) - scaled(no)


def accept_boundary(values, positive):
    ordered = sorted((v for v, p in zip(values, positive, strict=True) if p), reverse=True)
    check(ordered, "no answerable questions")
    need = (3 * len(ordered) + 3) // 4
    boundary = ordered[need - 1]
    check(
        sum(v > boundary for v in ordered) < need <= sum(v >= boundary for v in ordered),
        "bad boundary",
    )
    return dict(
        boundary=boundary,
        required=need,
        positive=len(ordered),
        accepted=sum(v >= boundary for v in ordered),
        rejected_negative=sum(
            not p and v < boundary for v, p in zip(values, positive, strict=True)
        ),
    )
