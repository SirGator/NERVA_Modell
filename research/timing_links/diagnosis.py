"""Exploratory attribution of the first missed hop, with fixed primary scores."""

import argparse
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

from link_learning.analysis import check, path
from link_learning.schedule import assignments, choice
from selectivity.tables import write

from .analysis import CLOCKS, readout, rows


@cache
def geometry(family):
    sites, maps, _ = assignments(family)
    return [sum(1 << j for j in ports) for layer in sites for ports in layer], maps


def classify(groups, expected, masks, spikes):
    active = 0
    for _, cell in spikes:
        active |= 1 << cell
    for stage, mask in enumerate(masks, 1):
        possible = groups[4 * stage : 4 * stage + 4]
        counts = [(mask & sites).bit_count() for sites in possible]
        k = expected[stage]
        if choice(counts) == k:
            continue
        if counts[k] >= 4:
            return stage, "tied" if counts[k] == max(counts) else "outscored"
        if (active & possible[k]).bit_count() >= 4:
            return stage, "off_clock"
        return stage, "insufficient"
    return 0, "passed"


def diagnose(folder):
    cases = {(r["id"], r["clock"], r["cue"]): r for r in rows(folder / "cases.csv.gz")}
    totals = defaultdict(Counter)
    for probe in rows(folder / "probes.csv.gz"):
        if (probe["step"], probe["start"]) != ("4", "0") or probe["view"] not in ("clean", "omit"):
            continue
        spikes = [tuple(map(int, s.split(":"))) for s in probe["events"].split()]
        check(len(spikes) == int(probe["spikes"]), "spike count")
        for clock, width in CLOCKS.items():
            r = cases[probe["id"], clock, probe["cue"]]
            groups, maps = geometry(int(r["family"]))
            expected = path(maps, int(probe["cue"]), r["arm"])
            masks = [int(probe[f"{clock}_{k}"], 16) for k in (1, 2, 3)]
            check(readout(spikes, groups, 0, width)[1] == masks, "mask mismatch")
            stage, reason = classify(groups, expected, masks, spikes)
            check(int(r[probe["view"] + "4"]) == int(stage == 0), "diagnosis disagrees")
            counts = totals[r["group"], r["condition"], r["arm"], clock, probe["view"]]
            counts[reason] += 1
            if stage:
                counts["at_" + str(stage)] += 1
            counts["n"] += 1
    fields = [
        "n",
        "passed",
        "at_1",
        "at_2",
        "at_3",
        "insufficient",
        "off_clock",
        "tied",
        "outscored",
    ]
    write(
        folder / "diagnosis.csv",
        [
            dict(group=g, condition=d, arm=a, clock=c, view=v, **{f: counts[f] for f in fields})
            for (g, d, a, c, v), counts in totals.items()
        ],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    diagnose(p.parse_args().folder)
