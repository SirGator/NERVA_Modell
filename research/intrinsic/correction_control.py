"""H174. A descriptive control with the same number of copies per cue and wording."""
import argparse
from collections import Counter
from itertools import combinations
from math import comb
from pathlib import Path

from observatory import journal
from . import correction_study as lab, terminal_audit as k
from .audit import require


def matched(traces):
    """Count all distinct placements. This is a finite comparison, not independent samples."""
    scores = Counter({(0,0):1})
    hits = full = 0
    size = 1
    for trace in traces:
        require(len(trace) == 4 and set(trace) <= set("CS"), "unexpected output")
        hits += sum(a == b for a,b in zip(trace,"CSCS",strict=True))
        full += int(trace == "CSCS")
        n = trace.count("C")
        size *= comb(4,n)
        next_scores = Counter()
        for positions in combinations(range(4),n):
            right = sum((i in positions) == (i%2 == 0) for i in range(4))
            for (h,f),count in scores.items():
                next_scores[h+right,f+int(right == 4)] += count
        scores = next_scores
    require(sum(scores.values()) == size and sum(h*v for (h,_),v in scores.items()) == 2*len(traces)*size,
            "randomization accounting")
    return dict(observed=hits,full=full,total=size,at_least_hits=sum(v for (h,_),v in scores.items() if h>=hits),
                at_least_full=sum(v for (_,f),v in scores.items() if f>=full),
                hist=[[h,f,v] for (h,f),v in sorted(scores.items())])


def measure(root):
    folder = root/"tests"
    audit = k.read(folder/"audit.json")
    require(audit["protocol"] == "H174" and audit["replayed"] and audit["role"] == "tests"
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "audit")
    responses = {(r["arm"],r["cue"],r["base"]):r["responses"] for r in audit["quartets"]}
    require(len(responses) == len(audit["quartets"]) == 24, "coverage")
    for arm in lab.ARMS:
        tests = [responses[arm,c,b] for c in "pz" for b in (34,38,42)]
        print(arm,journal.compact(matched(tests)))
        print(arm,"Simply",journal.compact(matched(tests[2::3])))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    measure(cli.parse_args().archive.resolve())
