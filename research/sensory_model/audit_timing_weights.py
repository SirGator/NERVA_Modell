"""Recreate post-training changes and match timeliness case by case to the intact network."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from sensory_organization.audit_temporal import observed
from sensory_organization.trials import read

from .audit_orienting import audit as replay
from .audit_time_suppression import check_design
from .audit_timing_pairs import expected, verify_exposure
from .cohort import records

SEEDS = range(31560, 31568)
MODES = ["nominal", "lead22", "split22", "abort2"]
NAMES = {
    "unchanged",
    "global",
    "reset_input",
    "reset_inner",
    "mean_inner",
    "mean_input",
    "mean_both",
    "rotate_input",
    "rotate_inner",
    "rotate_both",
}


def matches(response, mode):
    start = MODES.index(mode) * 156
    out = []
    for i, t in enumerate(response["tests"][start : start + 156]):
        schedule = observed(t)
        times = sorted(j for j, b in schedule.items() if (b >> 675) % (2**128))
        target = times[3 + int(mode == "split22")] + 50
        if schedule.get(target, 0) >> 931 & 63 == 63:
            out.append(i)
    return set(out)


def recount(x, reference, name, row, results):
    record = x["triggers"][str(row["seed"])][name]
    if record["changed"] != row["timing_probe"]["changed"]:
        raise ValueError("different contact count")
    for j, key in enumerate(("input", "inner")):
        results[key] += row["timing_probe"]["changed"][j]
    for mode in ("lead22", "split22"):
        base = matches(reference, mode)
        outcome = matches(row, mode)
        if sum(2**i for i in outcome) != record[mode]:
            raise ValueError("different timely cases")
        results[mode + "_gain"] += len(outcome - base)
        results[mode + "_loss"] += len(base - outcome)
        results[mode + "_wins"] += len(outcome) > len(base)


def audit(rows, x, seeds=SEEDS, names=NAMES):
    totals = {k: Counter() for k in names}

    def checked():
        reference = None
        clock, exposure = expected("h4")
        for group in rows:
            meta = group["description"]
            k, s = meta["name"], meta["spec"]
            if (
                k not in names
                or s.get("timing_probe") != k
                or s.get("fragment") != 3
                or s.get("timing_exposure") != exposure
            ):
                raise ValueError("changed test intervention")
            check_design(group, clock, MODES, lessons=192)
            a, b = [r["response"] for r in group["records"]]
            if k == "unchanged":
                reference = (a, b)
            if reference is None or a["timing_probe"] != b["timing_probe"]:
                raise ValueError("missing matched reference or different timing contacts")
            for initial, actual in zip(reference, (a, b), strict=True):
                if any(
                    initial[key] != actual[key]
                    for key in ("seed", "training", "boundaries", "weights")
                ):
                    raise ValueError("changed learning before intervention")
            for mode in ("lead22", "split22"):
                if matches(a, mode) != matches(b, mode):
                    raise ValueError("unmatched trigger windows")
            recount(x, reference[0], k, a, totals[k])
            yield group

    counts = replay(checked(), x, seeds, names, extra_lessons=verify_exposure)
    if (
        x["pairs"] != totals
        or set(x["triggers"]) != set(map(str, seeds))
        or any(set(block) != set(names) for block in x["triggers"].values())
    ):
        raise ValueError("different totals of gained or lost cases")
    return counts | {"probe_weights": counts["runs"] * 6144}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
