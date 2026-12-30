"""Cross-check every final paired choice and the equality of individual motor times."""

import random
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from .audit_confirmation import fires
from .trials import read


def recount(trials, estimates):
    observed = set()
    stats = Counter()
    reference = {}
    for trial in trials:
        meta = trial["description"]
        name = meta["name"]
        s = meta["seed"]
        swap, mode, width, first = name.split("-")
        ident = s, swap, mode, width, first
        if ident in observed:
            raise ValueError("duplicate repetition plan")
        observed.add(ident)
        pools = list(range(4))
        random.Random(f"ports/{s}").shuffle(pools)
        target = estimates["starts"][str(s)][name]
        stages = [
            {r["step"]: r for r in record["response"]["series"]} for record in trial["records"]
        ]
        for t in (72, 84, 96, 108, 120):
            for j, label in enumerate(("a", "b")):
                wins = []
                for idx, b in product(range(6), range(2)):
                    worlds = (b, b + 2) if j == 1 else (b * 2, b * 2 + 1)
                    ok = [
                        fires(stages[w][t]["responses"][6 + j * 6 + idx])
                        == pools[2 * j + ((idx % 2) ^ bit)]
                        for bit, w in enumerate(worlds)
                    ]
                    wins.append(all(ok))
                if abs(sum(wins) / 12 - target[str(t)][label]) > 1e-10:
                    raise ValueError("changed outcome")
                stats["decisions"] += 12
        for w, panel in enumerate(stages):
            k = s, swap, mode, w
            x = panel[120]["responses"]
            if k not in reference:
                if (width, first) != ("1", "a"):
                    raise ValueError("unexpected comparator")
                reference[k] = x
            else:
                stats[mode + "-pairs"] += 1
                stats[mode + "-identical"] += reference[k] == x
                stats[mode + "-same-times"] += all(
                    p["motor"] == q["motor"] for p, q in zip(reference[k], x, strict=True)
                )
    if observed != set(
        product(range(30100, 30108), "01", ("both", "motor"), ("1", "2", "3", "4", "6", "12"), "ab")
    ):
        raise ValueError("incomplete spacing series")
    return dict(stats)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(recount(read(args.archive), read(args.estimates)))
