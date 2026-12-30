"""Confirm transfer of visually cued selection across held-out pairs and new inputs."""

from math import comb
from statistics import mean

from .estimates import estimate
from .temporal import REVISION, build, capture, check_family, choose, describe, run
from .temporal import designs as pilot
from .trials import targets

SEEDS = list(range(30380, 30416))
ARMS = ("paired", "mixed", "no_gate", "no_motor", "NS", "SN", "variable", "variable_low")
PRIMARY = {
    "timing": ("new", "full", ("mixed",)),
    "learning": ("new", "full", ("NS", "SN")),
    "unfamiliar": ("unfamiliar", "exact", ("no_gate",)),
}
MINIMUM = 0.05
ALPHA = 0.05 / len(PRIMARY)


def designs():
    base = pilot()
    return {k: base[k] for k in ARMS}


def singles(n, cases):
    address = targets(n, 0)
    out = {}
    for key, offset in (("single_seen", 144), ("single_new", 192)):
        hit, quiet, both = [], [], []
        for i in range(48):
            item, role = divmod(i, 4)
            slot, query = divmod(role, 2)
            want = slot ^ query
            hit.append(choose(cases[want][offset + i]) == address[item % 4])
            quiet.append(choose(cases[1 - want][offset + i]) == -2)
            both.append(hit[-1] and quiet[-1])
        out[key] = {
            "hit": mean(hit),
            "quiet": mean(quiet),
            "both": mean(both),
            "complete": mean(all(both[i : i + 4]) for i in range(0, 48, 4)),
        }
    return out


def comparison(table, stage, metric, controls):
    values = [
        s["paired"][stage][metric] - mean(s[k][stage][metric] for k in controls)
        for s in table.values()
    ]
    n = len(values)
    better = sum(v > MINIMUM for v in values)
    tail = sum(comb(n, k) for k in range(better, n + 1)) / (2**n)
    return estimate(values, 1 - ALPHA) | {"above_minimum": better, "binomial_tail": tail}


def report(rows):
    x = describe(rows)
    if list(x["starts"]) != list(map(str, SEEDS)) or set(x["means"]) != set(ARMS):
        raise ValueError("unexpected visual panel")
    for row in rows:
        meta = row["description"]
        n, name, spec = meta["seed"], meta["name"], meta["spec"]
        cases = check_family(n, spec, row["records"])
        scores = singles(n, cases)
        x["starts"][str(n)][name].update(scores)
        if len(build(n, 0, spec)["lessons"]) != 96:
            raise ValueError("unequal practice")
    for name in ARMS:
        for key in ("single_seen", "single_new"):
            x["means"][name][key] = {
                k: mean(s[name][key][k] for s in x["starts"].values())
                for k in x["starts"][str(SEEDS[0])][name][key]
            }
    x["primary"] = {name: comparison(x["starts"], *spec) for name, spec in PRIMARY.items()}
    return x


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check_family)
