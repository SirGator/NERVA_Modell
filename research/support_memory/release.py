"""Separate a fixed emission budget from a threshold for single questions."""

from capability_lab.experiment import check
from response_memory.verify import scaled


def score(row):
    yes, no = row
    return scaled(yes) - scaled(no)


def sort_order(values):
    return sorted(range(len(values)), key=lambda i: -values[i])


def top(values, k):
    check(0 <= k <= len(values), "bad release count")
    ids = set(sort_order(values)[:k])
    return [i in ids for i in range(len(values))]


def accept(values, cut):
    return [v >= cut for v in values]


def threshold(values, k):
    check(0 <= k <= len(values) and values, "need nonempty calibration")
    return values[sort_order(values)[k - 1]] if k else max(values) + 1


def plan(values, policy, strategy):
    cuts = {
        "evidence": policy["evidence"]["boundary"],
        "useful": strategy["stats"]["useful"]["best"]["boundary"],
    }
    k = sum(accept(values["evidence"], cuts["evidence"]))
    for key, v in values.items():
        if key not in cuts:
            cuts[key] = threshold(v, k)
    return dict(
        cuts=cuts,
        cal_emitted=k,
        cal_n=len(values["evidence"]),
        actual={k: sum(accept(values[k], v)) for k, v in cuts.items()},
    )


def actions(values, cal):
    n = len(values["evidence"])
    check(all(len(s) == n for s in values.values()), "length mismatch")
    single = {k: accept(values[k], v) for k, v in cal["cuts"].items()}
    limits = dict(
        standard=sum(single["evidence"]), small=sum(single["useful"]), quarter=n // 4, half=n // 2
    )
    result = {name: {k: top(v, count) for k, v in values.items()} for name, count in limits.items()}
    for k, name in [("standard", "evidence"), ("small", "useful")]:
        check(result[k][name] == single[name], "threshold and budget disagree")
    return dict(**result, single=single)
