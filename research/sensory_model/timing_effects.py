"""Separate early and late triggers and count contact updates during the unlabelled phase."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.audit_temporal import observed
from sensory_organization.trials import read

from .clock_replay import FIELD
from .cohort import records


def firing(trial):
    events = observed(trial)
    ticks = [t for t, b in events.items() if b >> 931 & 63]
    if len(ticks) > 1:
        raise ValueError("the six triggers disagree")
    return ticks[0] if ticks else None


def analyze(rows, x):
    seen = set()
    counts = {}
    for row in rows:
        meta = row["description"]
        key, seed = meta["name"], str(meta["seed"])
        modes = meta["spec"]["modes"]
        if (key, seed) in seen:
            raise ValueError("duplicate observation")
        seen.add((key, seed))
        a, b = [r["response"] for r in row["records"]]
        for kind in ("tests", "training"):
            for t, u in zip(a[kind], b[kind], strict=True):
                if [(i, v >> 675) for i, v in observed(t).items() if v >> 675] != [
                    (i, v >> 675) for i, v in observed(u).items() if v >> 675
                ]:
                    raise ValueError("timing depends on the demonstration")
        vals = counts.setdefault(key, Counter())
        for j, k in ((3, "input"), (4, "inner")):
            vals[k] += sum(t["changes"][j] for t in a["training"][96:])
        for mode in ("lead22", "split22"):
            start = modes.index(mode) * 156
            events = Counter()
            for t in a["tests"][start : start + 156]:
                when = firing(t)
                signals = observed(t)
                raw = [i for i, v in signals.items() if (v >> 675) & FIELD]
                right = raw[3 if mode == "lead22" else 4] + 50
                if when is not None and when < right:
                    events["early_fragment"] += 1
                elif when == right:
                    events["timely"] += 1
                elif when is None:
                    events["missing"] += 1
                else:
                    events["late"] += 1
                relays = sum(
                    ((v >> 1321) & ((1 << 192) - 1)).bit_count()
                    for i, v in signals.items()
                    if i < 1200
                )
                events["precursor_relays"] += relays
            target = x["starts"][seed][key][mode]
            if events["timely"] != round(target["timely"] * 156):
                raise ValueError("disagreement on the target fragment")
            vals.update({mode + "_" + s: v for s, v in events.items()})
    if seen != {(k, n) for k in x["means"] for n in x["starts"]}:
        raise ValueError("incomplete coverage")
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    x = read(args.estimates)
    for k, v in analyze(records(args.archive), x).items():
        print(k, dict(v))
