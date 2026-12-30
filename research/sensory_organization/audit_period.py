"""Cross the extended probes with the original five streams, down to the last spike."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from .audit_return import match, outputs, wiring
from .trials import read


def compare(original, tests, estimates):
    first = {
        (t["description"]["seed"], t["description"]["name"][5:]): t["records"]
        for t in original
        if t["description"]["name"].startswith("base-") and t["description"]["seed"] < 30208
    }
    if len(first) != 32:
        raise ValueError("incomplete original sample")
    seen = set()
    counts = Counter()
    for row in tests:
        key = row["description"]["name"]
        seed = row["description"]["seed"]
        if (key, seed) in seen:
            raise ValueError("duplicate period")
        seen.add((key, seed))
        a, b, period = map(int, key.split("-"))
        base = first[seed, f"{a}-{b}"]
        ports, sensors = wiring(seed)
        series = []
        prior = []
        for old, r in zip(base, row["records"], strict=True):
            f = old["response"]["forecast"]
            g = r["response"]["forecast"]
            orig = f["batches"][0]["tests"]
            later = g["batches"][0]["tests"]
            if (
                (period == 32000 and orig != later[:120] + later[-5:])
                or len(later) != 413
                or f["reply"] != g["reply"]
                or f["exposure"] != g["exposure"]
            ):
                raise ValueError("original trajectory or weight history differs")
            series.append(later)
            prior.append(orig)
            for u, v in zip(orig, later[:120] + later[-5:], strict=True):
                if u["before"] != v["before"] or [
                    z for z in u["after"] if z[0] not in ports[2:]
                ] != [z for z in v["after"] if z[0] not in ports[2:]]:
                    raise ValueError("changed upstream event during period intervention")
                counts["identical" if u == v else "different"] += 1
        for stage, begin in (("seen", 0), ("new", 12)):
            solved = []
            for q in range(begin, begin + 12):
                action = (q // 2) % 2 ^ a
                if not all(
                    match(x[q:120:24], ports, sensors, action, q % 2, w, b)["sequence"]
                    for w, x in enumerate(prior)
                ):
                    continue
                solved.append(q)
                ok = all(
                    match(x[q:120:24], ports, sensors, action, q % 2, w, b)["sequence"]
                    for w, x in enumerate(series)
                )
                recorded = dict(estimates["starts"][str(seed)][key][stage])[q]
                if recorded["original_sequence"] != ok:
                    raise ValueError("different five-track outcome")
                counts["retained"] += ok
                for w, x in enumerate(series):
                    goal = action ^ q % 2 ^ w ^ b
                    initial = outputs(x[q], ports)[0][0]
                    for pos, t in enumerate((12000, 34140, 34141, 34740, 34741, 40000)):
                        for inv in (0, 1):
                            v = x[q + (5 + 2 * pos + inv) * 24]
                            if x[q]["before"] != v["before"] or [
                                z for z in x[q]["after"] if z[1] < t
                            ] != [z for z in v["after"] if z[1] < t]:
                                raise ValueError("changed prehistory")
                            lamp = goal ^ b ^ inv
                            if {c for c, s in v["after"] if s == t and c >= 916} != sensors[lamp]:
                                raise ValueError("missing lamp spike")
                            observed = outputs(v, ports)
                            correct = [(initial, goal)]
                            if inv or t + 1500 - initial >= period:
                                correct.append((t + 1500, goal ^ inv))
                            if observed != correct:
                                raise ValueError("unexpected late response")
                            counts["later"] += 1
                            if not inv and t + 1500 - initial == period:
                                counts["on_edge"] += 1
                            if not inv and t + 1500 - initial == period - 1:
                                counts["before_edge"] += 1
            if solved != [pair[0] for pair in estimates["starts"][str(seed)][key][stage]]:
                raise ValueError("different original successes")
            counts[f"{stage}-{period}"] += len(solved)
    if len(seen) != 64:
        raise ValueError("missing family")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for k in ("original", "trials", "report"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    print(compare(read(a.original), read(a.trials), read(a.report)))
