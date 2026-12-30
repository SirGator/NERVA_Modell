"""Evaluate different hemisphere sizes and balanced directions of bridge plasticity."""

import json
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from statistics import mean

from .estimates import estimate
from .graph_audit import panel
from .measures import pairs
from .recruitment import ordered
from .survey import BASE, ring
from .trials import assemble, collect, read, verify, write

REVISION = "fbf2aad9923ef853110e4c4ba453992a40d1364d"
SEEDS = list(range(29500, 29532))
SIZES = (60, 80, 120, 160, 240, 320, 360, 400, 420)
BUDGETS = (0, 1, 3)
ROLES = ("from_left", "from_right")
FIELDS = (
    "kept",
    "acquire",
    "old",
    "new",
    "both",
    "accuracy",
    "tie",
    "silent",
    "known",
    "spikes",
    "late",
)


def layouts():
    return {f"n{n}-{b}": ring(2, b, split_at=n) for n, b in product(SIZES, BUDGETS)} | {
        f"n{n}-{r}": ring(
            2, 1, split_at=n, learning=[[True, r == "from_left"], [r == "from_right", True]]
        )
        for n, r in product((120, 240, 360), ROLES)
    }


def designs():
    return ordered({k: {"settings": BASE, "layout": v} for k, v in layouts().items()})


def graph_check(binary, seed):
    summary = panel(binary, seed, layouts())
    for n, r in product((120, 240, 360), ROLES):
        if summary[f"n{n}-{r}"] != summary[f"n{n}-1"]:
            raise ValueError("plasticity restriction changed the graph")
    return summary


def aggregate(rows):
    groups = {f"s{n}-{b}": (f"n{n}-{b}", f"n{480 - n}-{b}") for n in SIZES[:5] for b in BUDGETS}
    groups.update(
        {
            "small": ("n120-from_left", "n360-from_right"),
            "large": ("n120-from_right", "n360-from_left"),
            "equal": ("n240-from_left", "n240-from_right"),
        }
    )
    return {
        group: {
            s: {field: mean(rows[arm][s][field] for arm in members) for field in FIELDS}
            for s in SEEDS
        }
        for group, members in groups.items()
    }


def estimates(rows):
    grouped = aggregate(rows)

    def contrast(x, y, primary):
        return {
            k: estimate(
                [grouped[x][s][k] - grouped[y][s][k] for s in SEEDS],
                0.975 if primary and k == "kept" else 0.95,
            )
            for k in FIELDS
        }

    size = {
        f"s{n}-{b}": contrast(f"s{n}-{b}", f"s240-{b}", n == 120 and b == 1)
        for n, b in product(SIZES[:4], BUDGETS)
    }
    direction = contrast("small", "large", True)
    means = {
        k: {field: mean(r[field] for r in sample.values()) for field in FIELDS}
        for k, sample in grouped.items()
    }
    return {
        "primary": {"size": size["s120-1"]["kept"], "direction": direction["kept"]},
        "direction": direction,
        "size": size,
        "means": means,
        "starts": {k: {str(s): v for s, v in sample.items()} for k, sample in rows.items()},
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", default=5, type=int)
    p.add_argument("--estimates", required=True, type=Path)
    arg = p.parse_args()
    if bool(arg.binary) != bool(arg.folder):
        p.error("specify both folder and binary")
    if arg.binary:
        graphs = {str(s): graph_check(arg.binary, s) for s in SEEDS}
        write(arg.archive.with_name("asymmetry-graphs.json.gz"), graphs)
        costs = collect(arg.binary, arg.folder, SEEDS, designs(), arg.jobs, revision=REVISION)
        print(json.dumps(costs), flush=True)
        write(arg.archive, assemble(arg.folder, SEEDS, designs(), revision=REVISION))
    data = read(arg.archive)
    verify(data, SEEDS, designs(), revision=REVISION)
    result = estimates(pairs(data))
    write(arg.estimates, result)
    print(json.dumps(result["primary"]))
