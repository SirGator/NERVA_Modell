"""Independently verify matched contradictory controls and same-position choice reversals."""

import random
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

from .audit_confirmation import fires
from .trials import read


def recount(trials, result):
    names = ("relay38", "plain51", "relay51", "plain38")
    history = ("SS", "SN", "NS")
    starts = range(29760, 29796)
    observed = {}
    answers = {}
    total = Counter()
    for trial in trials:
        meta = trial["description"]
        n = meta["seed"]
        c, h = meta["name"].split("-")
        ident = (n, c, h)
        if ident in observed:
            raise ValueError("duplicate trial")
        observed[ident] = trial
        pools = list(range(4))
        random.Random(f"ports/{n}").shuffle(pools)
        signals = [r["response"]["series"][-1]["responses"] for r in trial["records"]]
        for tag, offset in (("seen", 144), ("new", 192)):
            counts = Counter()
            for group in range(12):
                start = offset + 4 * group
                wanted = pools[group % 4]
                pairs = [tuple(fires(x[start + i]) for x in signals) for i in range(4)]
                yes = (wanted, None)
                no = (None, wanted)
                counts["query"] += int(pairs[:2] == [yes, no]) + int(pairs[2:] == [no, yes])
                counts["slot"] += int(pairs[::2] == [yes, no]) + int(pairs[1::2] == [no, yes])
                counts["full"] += pairs == [yes, no, no, yes]
            for k, den in (("query", 24), ("slot", 24), ("full", 12)):
                if result["starts"][str(n)][meta["name"]][tag + "-" + k] != counts[k] / den:
                    raise ValueError("different reversal count")
                total[k] += den
            if tag == "new":
                answers[ident] = counts["query"]
    if set(observed) != set(product(starts, names, history)):
        raise ValueError("different studies")
    rng = np.random.default_rng(20261230)
    indices = rng.integers(36, size=(99999, 36))
    for c in names[:2]:
        stats = result["primary"][c]
        delta = np.array(
            [2 * answers[n, c, "SS"] - answers[n, c, "SN"] - answers[n, c, "NS"] for n in starts]
        )
        direct = delta[indices].sum(axis=1) / (36 * 48)
        if abs(stats["mean"] - delta.mean() / 48) > 1e-10 or not np.allclose(
            stats["interval"], np.quantile(direct, [0.0125, 0.9875]), rtol=0, atol=1e-10
        ):
            raise ValueError("different interval or mean")
    return dict(total)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(recount(read(args.archive), read(args.estimates)))
