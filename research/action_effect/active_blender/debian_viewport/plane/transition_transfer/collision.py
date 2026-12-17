"""Exploratory address-only collisions on observed poses. No stimulus selection or corrections."""

from collections import Counter
from itertools import combinations

from baby0.vm import require
from neural_scaling import runner

from . import capture as c, export


def describe(pulses):
    counts, first = Counter(), {}
    for time, address in pulses:
        counts[address] += 1
        first[address] = min(first.get(address, time), time)
    return counts, first


def compare(codes):
    groups = {position: describe(code) for position, code in codes.items()}
    for a, b in combinations(sorted(groups), 2):
        n, t = groups[a]
        m, u = groups[b]
        if n.keys() != m.keys():
            continue
        delays = [abs(t[address] - u[address]) for address in t if t[address] != u[address]]
        yield {"poses": [a, b], "addresses": len(n), "counts": [n.total(), m.total()],
               "first_excess": dict(n - m), "second_excess": dict(m - n),
               "changed_arrivals": len(delays), "range_us": [min(delays), max(delays)] if delays else []}


def diagnose(data, name):
    def support(code):
        return frozenset(i for _, i in code)

    base = runner.load(c.bank.ARCHIVE)
    overlap = set(map(support, data[name].values())) & set(map(support, base[name].values()))
    first = export.original.audit(data["sessions"][0])
    codes = {p: data[name][d] for p, d in first.items()}
    require(all(data[name][row[when]] == codes[tuple(row[when + "_pose"])] for s in data["sessions"]
                for row in export.original.history(s) for when in ("before", "after")),
            "time code must be stable across both recordings to use one code per pose")
    return {"overlap_with_base": len(overlap), "within_scene": list(compare(codes))}


if __name__ == "__main__":
    bundle = runner.load(c.ARCHIVE)
    for field in ("coarse", "stimuli"):
        print(field, diagnose(bundle, field))
