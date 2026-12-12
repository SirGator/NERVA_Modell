"""Exploratory H131 fragment counts conditional on each trial's actual key multiset."""
import argparse
from collections import Counter
from fractions import Fraction
from math import comb, perm, prod
import os
from pathlib import Path

from observatory import journal
from .audit import require
from .terminal_audit import COMMANDS, read


def occurrences(taps, target):
    tape = tuple(taps)
    return sum(tape[i:i+len(target)] == tuple(target) for i in range(len(tape)-len(target)+1))


def distribution(taps, target):
    """Binomial moments from disjoint occurrences, then exact inversion."""
    k, n = len(target), len(taps)
    require(k and len(set(target)) == k, "distinct symbols required")
    counts = Counter(taps)
    limit = min(counts[c] for c in target)
    moments = []
    for j in range(limit+1):
        # Compress j non-overlapping k-symbol blocks to j single places.
        placements = comb(n-(k-1)*j, j)
        assignments = prod(perm(counts[c], j) for c in target)
        moments.append(Fraction(placements*assignments, perm(n, k*j)))
    pmf = [sum((-1)**(j-i)*comb(j, i)*moments[j] for j in range(i, limit+1)) for i in range(limit+1)]
    require(sum(pmf) == 1 and min(pmf) >= 0, "invalid probabilities")
    return pmf


def convolve(a, b):
    result = [Fraction()]*(len(a)+len(b)-1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            result[i+j] += x*y
    return result


def group(trials, target):
    pmf, found = [Fraction(1)], []
    for trial in trials:
        taps = trial["taps"]
        pmf = convolve(pmf, distribution(taps, target))
        hits = occurrences(taps, target)
        if hits:
            found.append(dict(trial=trial["trial"], hits=hits))
    total = sum(v["hits"] for v in found)
    mean = sum(i*p for i, p in enumerate(pmf))
    require(sum(pmf) == 1 and pmf[total] > 0, "missing outcome")
    return dict(observed=total, found=found, mean=str(mean), at_least=str(sum(pmf[total:])),
                distribution=[str(p) for p in pmf])


def analyze(root):
    results = {}
    for phase in ("train", "tests"):
        folder = root/phase
        data = read(folder/"audit-quick.json")
        require(data["protocol"] == "H131" and data["role"] == phase and
                data["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "wrong study")
        trials = [t for x in data["arms"].values() for t in x["trials"]]
        require(sorted(t["trial"] for t in trials) == list(range(32)), "missing trials")
        results[phase] = {task: {"".join(keys[:-1]): group([t for t in trials if t["task"]%2 == i], keys[:-1])
                                for keys in COMMANDS} for i, task in enumerate(("contents", "location"))}
    return results


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve prior report")
    journal.store(args.output, analyze(args.archive))
