"""Identify both endogenous latencies and compare individual trigger traces, failures included."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from .audit_return import outputs, wiring
from .trials import read


def scan(rows, late):
    totals = Counter()
    traces = {}
    for row in rows:
        meta = row["description"]
        seed, k = meta["seed"], meta["name"]
        ports, _ = wiring(seed)
        cfg = meta["spec"]["response"]["inhibition"]
        times = meta["spec"]["test_times"]
        for w, record in enumerate(row["records"]):
            batch = record["response"]["forecast"]["batches"][0]["tests"]
            for i in range(12, 24):
                cases = batch[i:264:24]
                history = [outputs(q, ports) for q in cases]
                traces[seed, w, k, i] = history
                first = history[0]
                wanted = (i // 2) % 2
                if (
                    cases[0]["action"] != wanted
                    or len(first) != 1
                    or first[0][1] != (wanted ^ i % 2 ^ w)
                ):
                    continue
                when = first[0][0]
                gate = {t for c, t in cases[0]["after"] if 948 <= c < 964}
                if len(gate) != 1 or when not in (3641, 4241):
                    raise ValueError("unexplained latency")
                suppression = gate.pop() + cfg["delay"]
                if k == "local":
                    totals[f"trigger_{when}"] += 1
                for j, t in enumerate(times):
                    blocked = history[1 + 2 * j] == first
                    if blocked != (cfg["weight"] > 0 and t + 1300 >= suppression):
                        raise ValueError("unexplained suppression boundary")
                    totals["boundaries"] += 1
    for (s, w, key, i), v in traces.items():
        if key not in ("local", "feedback"):
            continue
        other = "feedback_early" if key == "local" else "local_late"
        if traces[s, w, other, i] != v:
            raise ValueError("different reply trace after matching latency")
        totals["matched"] += len(v)
        if key == "local":
            for j, (u, h) in enumerate(zip(v, traces[s, w, "feedback", i], strict=True)):
                if u != h:
                    totals["changed"] += 1
                    if j not in (3, 4, 5, 6):
                        raise ValueError("a difference outside the predicted interval")
    return dict(totals, shift_us=600 if late else 0)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("early", type=Path)
    p.add_argument("late", type=Path)
    args = p.parse_args()
    for path, late in ((args.early, False), (args.late, True)):
        print(scan(read(path), late))
