"""Descriptive rank statistics for physical keys. Uses no VM or model."""
import argparse
from collections import Counter
import json
from pathlib import Path

from observatory import journal
from .audit import require
from .hundred_audit import lines
from .terminal_audit import PORTS


def ranks(rows):
    own = [r for r in rows if r["role"] == "own"]
    data = {port: Counter() for port in PORTS}
    tie = Counter()
    for r in own:
        bins = r["net"]["bins"]
        counts = r["net"]["motor"]
        best = max(counts)
        times = [next((i for i, b in enumerate(bins) if b["motor"][k]), len(bins)) for k in range(len(PORTS))]
        arrivals = [sum(b["motor_arrivals"][k] for b in bins) for k in range(len(PORTS))]
        candidates = [i for i, c in enumerate(counts) if c and c == best]
        if candidates:
            first = min(times[k] for k in candidates)
            early = [k for k in candidates if times[k] == first]
            last = [k for k in early if arrivals[k] == max(arrivals[x] for x in early)]
            label = ("count" if len(candidates) == 1 else "earliest" if len(early) == 1 else
                     "total" if len(last) == 1 else "tie")
            require(r["sent"] == ([PORTS[last[0]]] if len(last) == 1 else []), "ranking")
        else:
            require(not r["sent"], "unexpected key")
            early = []
            label = "no_pulses"
        tie[label] += 1
        for k, port in enumerate(PORTS):
            data[port].update(arrivals=arrivals[k], spikes=counts[k], active=int(counts[k] > 0),
                              lead=int(k in candidates), early=int(k in early), sent=int(r["sent"] == [port]))
    return dict(windows=len(own), decision_by=tie, keys=data)


def compare(train):
    watch, fixed = ([r for r in train if r["arm"] == a] for a in ("watch", "fixed"))
    require(len(watch) == len(fixed) == 192, "length")
    pairs = list(zip(watch, fixed, strict=True))
    end = next((i+1 for i, (a, b) in enumerate(pairs) if a["sent"] != b["sent"]), len(pairs))
    require(all(a["sensor"] == b["sensor"] and a["executed"] == b["executed"] and
                a["external"] == b["external"] for a, b in pairs[:end]), "pre-choice difference")
    ticks = [pair for a, b in pairs[:end] for pair in zip(a["net"]["bins"], b["net"]["bins"], strict=True)]
    first = {k: next((i+1 for i, (a, b) in enumerate(ticks) if a[k] != b[k]), None)
             for k in ("visual", "core", "motor_arrivals", "motor")}
    suppressed = next((i+1 for i, (a, b) in enumerate(pairs[:end]) if a["role"] == "observe" and
                       a["net"]["keys"] != b["net"]["keys"]), None)
    return dict(matched=end, first_tick=first, suppressed=suppressed,
                last=[r["sent"] for r in pairs[end-1]], different=sum(a["sent"] != b["sent"] for a, b in pairs))


def main(root):
    data = {}
    for study, phase in (("H105", "train"), ("H105", "tests"), ("H106", "live")):
        folder = root/study/phase
        if not (folder/"meta.json").exists():
            continue
        meta = json.loads((folder/"meta.json").read_text())
        if "completed" not in meta:
            continue
        require(journal.fingerprint(folder/"journal.jsonl") == meta["hashes"]["journal.jsonl"], "journal")
        rows = lines(folder/"journal.jsonl")
        data[phase] = dict(all=ranks(rows), groups={arm: ranks([r for r in rows if r["arm"] == arm])
                            for arm in dict.fromkeys(row["arm"] for row in rows)})
        if phase == "train":
            data[phase]["watch_fixed"] = compare(rows)
    print(journal.compact(data))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("intrinsic", type=Path)
    main(cli.parse_args().intrinsic)
