"""Report both association orders as one matched observation per graph seed."""

from argparse import ArgumentParser
from collections import defaultdict
from statistics import mean

from .inputs import TRAIN
from .scores import summarize
from .trials import check_family, read


def activity(trial):
    prepared = [r["response"] for r in trial["records"]]
    result = {}
    for index, key in enumerate(("first", "second")):
        practice = [r["practice"] for r in prepared]
        batch = [
            p
            for seq in practice
            for p in (seq[: len(seq) // 2] if index == 0 else seq[len(seq) // 2 :])
        ]
        for j, k in enumerate(("off", "early", "on_time")):
            result[f"{key}_{k}"] = mean(p[j] for p in batch)
    final = [r["series"][-1] for r in prepared]
    for k in ("spikes", "late", "inhibitory"):
        result[k] = mean(sum(q[k]) for r in final for q in r["responses"][12:24])
    return result


def measure(row):
    d = row["description"]
    spec = d["spec"]
    first = spec["first"]
    if first not in (0, 1):
        raise ValueError("unrecognized order")
    a, b = ("b_both", "a_both") if first else ("a_both", "b_both")
    rows = check_family(d["seed"], spec, row["records"])
    seen = summarize(rows, d["seed"], first=first, subset=TRAIN)
    tests = summarize(rows, d["seed"], first=first)
    end = tests["end"]
    retain = tests["retain_switches"]
    return {
        "known": (seen["end"]["a_both"] + seen["end"]["b_both"]) / 2,
        "acquire": tests["first"][a],
        "old": end[a],
        "new": end[b],
        "both": (end[a] + end[b]) / 2,
        "kept": retain["kept"] / retain["n"],
        "lost": retain["lost"] / retain["n"],
        "gained": retain["gained"] / retain["n"],
        "missed": retain["missed"] / retain["n"],
        "accuracy": (end["a"] + end["b"]) / 2,
        **{k: end[k] for k in ("silent", "tie", "complete", "full")},
        **activity(row),
    }


def pairs(data, metric=measure):
    """Check that the only configured difference within a pair is the block order."""
    result = defaultdict(dict)
    for i in range(0, len(data), 2):
        ab, ba = data[i : i + 2]
        left, right = (r["description"] for r in (ab, ba))
        name, sep, suffix = left["name"].rpartition("-")
        seed = left["seed"]
        if (
            not sep
            or suffix != "ab"
            or left["spec"]["first"] != 0
            or seed in result[name]
            or right != {**left, "name": name + "-ba", "spec": left["spec"] | {"first": 1}}
        ):
            raise ValueError("unmatched or repeated block order")
        x, y = metric(ab), metric(ba)
        if x.keys() != y.keys():
            raise ValueError("unmatched measurements")
        result[name][seed] = {k: (x[k] + y[k]) / 2 for k in x}
    return dict(result)


def average(sample):
    return {k: mean(r[k] for r in sample.values()) for k in next(iter(sample.values()))}


def describe(data):
    for name, sample in pairs(data).items():
        row = average(sample)
        # A ratio of counts, undefined when there were no successes before continued training.
        row["retention"] = row["kept"] / row["acquire"] if row["acquire"] else None
        yield {"name": name, "n": len(sample), **row}


if __name__ == "__main__":
    import json

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    args = parser.parse_args()
    for r in describe(read(args.archive)):
        print(json.dumps(r))
