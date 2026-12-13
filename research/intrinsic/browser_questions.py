"""Offline cross-check of one local browser control block. No access to a guest or to a model."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import re

RING = range(5)
CLARITY = ("ambiguous", "clear")
REPLY = ("relevant", "other")
TEST = ("immediate", "delayed")
DIGESTS = ("initial", "prefix", "learned", "retained", "test_view")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def summarize(rows, start):
    """Check all paired forks, including those with no inquiry or no output.

    The controlled other-ring condition has no alternative way to see the
    target rule. Blocks with free experiments require separate analyses.
    """
    require(type(start) is int and start in RING, "test start")
    index = {}
    for row in rows:
        key = tuple(row[k] for k in ("clarity", "reply", "test", "target", "other"))
        c, p, t, r, s = key
        require(c in CLARITY and p in REPLY and t in TEST and
                all(type(x) is int and x in RING for x in (r, s)), "invalid condition")
        require(key not in index, "duplicate condition")
        require(all(isinstance(row[k], str) and re.fullmatch("[0-9a-f]{64}", row[k])
                    for k in DIGESTS), "missing or invalid fingerprint")
        require(type(row["asked"]) is bool and type(row["visited"]) is bool and
                (not row["asked"] or row["visited"]), "inquiry without visit")
        answer = row["answer"]
        require(answer is None or type(answer) is int and answer in RING, "invalid answer")
        index[key] = row
    require(len(index) == 200, "incomplete block")
    for k in ("initial", "test_view"):
        require(len({x[k] for x in index.values()}) == 1, "different " + k)

    visits, asks, hits = Counter(), Counter(), Counter()
    for c, r, s in product(CLARITY, RING, RING):
        pair = [index[c, p, t, r, s] for p, t in product(REPLY, TEST)]
        require(len({(x["prefix"], x["asked"], x["visited"]) for x in pair}) == 1,
                "divergence before optional answer")
        first = pair[0]
        asks[c] += first["asked"]
        visits[c] += first["visited"]
        for p in REPLY:
            early, late = (index[c, p, t, r, s] for t in TEST)
            require(early["retained"] == early["learned"] == late["learned"],
                    "tests did not branch from one learned state")
        for t in TEST:
            a, b = (index[c, p, t, r, s] for p in REPLY)
            if not first["asked"]:
                require((a["retained"], a["answer"]) == (b["retained"], b["answer"]),
                        "reply effect without inquiry")
            for p, x in zip(REPLY, (a, b), strict=True):
                hits[c, p, t] += x["answer"] == (start + r) % 5

    # This is the premise of fremde_auskunft in CheckBrowserQuestions.
    for t, s in product(TEST, RING):
        group = [index["ambiguous", "other", t, r, s] for r in RING]
        require(len({(x["prefix"], x["visited"], x["asked"], x["retained"], x["answer"])
                     for x in group}) == 1,
                "possible target leak in blind control")
    result = {}
    for t in TEST:
        counts = {c: {p: hits[c, p, t] for p in REPLY} for c in CLARITY}
        delta = {c: counts[c]["relevant"] - counts[c]["other"] for c in CLARITY}
        result[t] = dict(correct=counts, advantage=delta,
                         interaction=delta["ambiguous"] - delta["clear"])
    return dict(worlds=25, visits=dict(visits), inquiries=dict(asks), tests=result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path, help="independently annotated local JSONL file")
    cli.add_argument("--start", type=int, required=True, choices=RING)
    args = cli.parse_args()
    with args.records.open(encoding="utf-8") as stream:
        print(json.dumps(summarize(map(json.loads, stream), args.start), indent=2))
