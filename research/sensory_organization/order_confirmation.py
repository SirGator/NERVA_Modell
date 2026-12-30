"""Confirm temporal order learning on held-out networks with two compulsory relays."""

import json
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
from statistics import mean

from .estimates import estimate
from .full_frames import CONTROL, REVISION, regional
from .graph_audit import audit, inspect
from .order_task import capture, check_family, metrics
from .trials import assemble, collect, digest, read, verify, write

SEEDS = list(range(29300, 29340))
MODES = ("per_cell", "per_contact")
ORIENTATIONS = ("split", "reverse")
GROUPS = ("seen", "new")


def designs():
    conditions = {
        f"{mode}-{t}": regional(0.30, timing=t, mode=mode, conditions=CONTROL)
        for t in ORIENTATIONS
        for mode in MODES
    }
    for k, options in {
        "sorted": {"training": "sorted"},
        "frozen": {"freeze": True},
        "identity": {"simple": True},
    }.items():
        conditions[k] = regional(0.30, timing="split", conditions=("ordered", "sorted"), **options)
    return conditions


def graph_check(binary, seed):
    report = {}
    for name, spec in list(designs().items())[:4]:
        job = spec["layout"]
        net = inspect(binary, seed, job)
        if net["seed"] != seed or any(net["layout"][q] != v for q, v in job.items()):
            raise ValueError("unexpected visual graph")
        summary = audit(net)
        inputs = net["afferents"]
        delays = net["afferent_delays"]
        if (
            len(delays) != 480
            or any(delays[240:])
            or net["motor_inputs"] != net["motor_inputs"][:8] * 4
        ):
            raise ValueError("incorrect sensory or motor wiring")
        slow = Counter()
        for row, times in zip(inputs, delays, strict=True):
            if not row:
                continue
            if not set(times) <= {350, 1550} or times.count(1550) not in (
                (8,) if job["afferent_timing"] == "per_contact" else (0, 16)
            ):
                raise ValueError("incorrect number of delayed contacts at recipient")
            slow.update(i for i, t in zip(row, times, strict=True) if t == 1550)
        if slow != {i: 15 for i in range(128)}:
            raise ValueError("incorrect number of delayed contacts per visual electrode")
        report[name] = summary | {"afferent_delays": digest(delays)}
    for k in ("graph", "sensory", "signs", "motor"):
        if len({r[k] for r in report.values()}) != 1:
            raise ValueError("changed contacts or polarity between arms")
    for mode in MODES:
        if len({report[mode + "-" + t]["afferent_delays"] for t in ORIENTATIONS}) != 1:
            raise ValueError("sensory delays changed with regional orientation")
    for t in ORIENTATIONS:
        if len({report[mode + "-" + t]["delays"] for mode in MODES}) != 1:
            raise ValueError("regional delays changed with sensory timing")
    return report


def value(panel, mode, condition, field):
    names = [mode + "-" + t for t in ORIENTATIONS] if mode in MODES else [mode]
    return [mean(panel[s][name][condition][field] for name in names) for s in SEEDS]


def compare(panel, group):
    key = "ordered_" + group
    x, y = [value(panel, mode, key, "adjacent") for mode in MODES]
    return estimate([b - a for a, b in zip(x, y, strict=True)], coverage=0.975)


def report(data):
    verify(data, SEEDS, designs(), revision=REVISION, checker=check_family)
    panel = {s: {} for s in SEEDS}
    for row in data:
        info = row["description"]
        name = info["name"]
        scores = metrics(row)
        if name == "frozen" and any(v["both"] for v in scores.values()):
            raise ValueError("untrained reversal")
        panel[info["seed"]][name] = scores
    primary = {k: compare(panel, k) for k in GROUPS}
    secondary = {}
    for group in GROUPS:
        main = "ordered_" + group
        stats = {}
        for mode in (*MODES, "identity", "sorted", "frozen"):
            fields = panel[SEEDS[0]][mode + "-split" if mode in MODES else mode][main]
            stats[mode] = {k: estimate(value(panel, mode, main, k)) for k in fields}
            if mode in MODES:
                for condition in CONTROL[1:]:
                    vals = value(panel, mode, condition + "_" + group, "adjacent")
                    stats[mode][condition] = estimate(vals)
        secondary[group] = stats
    return {
        "primary": primary,
        "secondary": secondary,
        "starts": {str(k): v for k, v in panel.items()},
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", type=int, default=5)
    p.add_argument("--estimates", type=Path, required=True)
    arg = p.parse_args()
    if bool(arg.binary) != bool(arg.folder):
        p.error("specify both binary and cache")
    if arg.binary:
        graphs = {str(s): graph_check(arg.binary, s) for s in SEEDS}
        write(arg.archive.with_name("order-graphs.json.gz"), graphs)
        costs = collect(
            arg.binary, arg.folder, SEEDS, designs(), arg.jobs, revision=REVISION, runner=capture
        )
        print(json.dumps(costs), flush=True)
        write(
            arg.archive,
            assemble(arg.folder, SEEDS, designs(), revision=REVISION, checker=check_family),
        )
    results = report(read(arg.archive))
    write(arg.estimates, results)
    print(json.dumps(results["primary"]))
