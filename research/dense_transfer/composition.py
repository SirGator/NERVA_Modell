"""Exploratory paired audit of isolated versus internally generated intermediate states."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from link_learning.analysis import check
from link_learning.schedule import assignments
from selectivity.tables import write

from .effects import rows


def compare(folder):
    masks = {
        (r["id"], int(r["cue"])): [int(r[key], 16) for key in ("at1", "at2", "at3")]
        for r in rows(folder, "probes")
        if (r["step"], r["start"], r["view"]) == ("4", "0", "clean")
    }
    totals = defaultdict(Counter)
    for r in rows(folder, "cases"):
        key = tuple(r[k] for k in ("group", "model", "overlap", "arm"))
        t = totals[key]
        groups = assignments(int(r["family"]), int(r["overlap"]))[0]
        direct = [int(r[f"link{i}_at4"]) for i in range(3)]
        chain = int(r["clean4"])
        t["cases"] += 1
        t["direct"] += sum(direct)
        t["all_direct"] += all(direct)
        t["chain"] += chain
        t["all_direct_but_not_chain"] += all(direct) and not chain
        t["chain_but_not_all_direct"] += chain and not all(direct)
        activity = masks[r["id"], int(r["cue"])]
        for stage, name in enumerate("yzw", 1):
            intended = set(groups[stage][int(r[name])])
            active = {j for j in range(256) if activity[stage - 1] & (1 << j)}
            t[name + "_exact"] += active == intended
            t[name + "_contains_all"] += intended <= active
            t[name + "_outside"] += len(active - intended)
            t[name + "_absent"] += len(intended - active)
    out = []
    for (group, model, o, arm), counts in sorted(totals.items()):
        check(counts["cases"] == 24, "paired denominator")
        out.append(dict(group=group, model=model, overlap=o, arm=arm, **counts))
    check(len(out) == 26, "condition count")
    write(folder / "composition.csv", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    compare(p.parse_args().folder)
