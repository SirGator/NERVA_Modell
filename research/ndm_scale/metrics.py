"""Read-only measurements on completed native histories."""

import argparse
import csv
import gzip
import io
import math
from collections import defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path
from statistics import median

from neural_scaling import runner as lab
from temporal_access.study import checksum

from .follow import jobs
from .study import HERE, NETWORKS, SIZES, WORLDS, check, check_anchor, design, get


def write(out, file, rows):
    data = io.StringIO()
    w = csv.DictWriter(data, fieldnames=rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    raw = data.getvalue().encode()
    if file.endswith(".gz"):
        raw = gzip.compress(raw, 6, mtime=0)
    (out / file).write_bytes(raw)


def classify(query, templates, label):
    scores = [Fraction(len(query & r), len(query | r) or 1) for r in templates]
    desired = scores.pop(label)
    competitor = max(scores)
    return float(desired), float(competitor), int(desired > competitor)


def ideal_bound(b, d, m):
    """Union bound in the isolated uniform sampling model, only for integer d."""
    if m < 3 or d < 3:
        return 0.0
    return min(b, b * math.comb(m, 3) * math.comb(d, 3) / math.comb(b - 1, 3))


def validate(data):
    a = data["anatomy"]
    n = data["job"]["n"]
    b = n - 14
    arm = data["job"]["arm"]
    desired = 64 * b
    if arm == "fraction":
        desired = round(b * (b - 1) * 64 / (65536 - 15))
    if arm == "fixed":
        desired = 242 * 64
    check(a["n"] == n and a["interior"] == desired and a["s"] == desired + 560, "size or degree")
    check(
        abs(sum(a["mass"]) - n) < 1e-6 and abs(sum(map(sum, a["contacts"])) - a["s"]) < 0.001,
        "soft masses",
    )
    check(abs(data["scale"] ** 3 - (n / 256 if arm == "density" else 1)) < 0.0001, "extent")
    check(len(data["ticks"]) == 10 and len(data["probes"]) == 14, "timing")
    check(
        data["layers"] == {"repeat": min(16, n // 256), "split": n // 256}.get(arm, 1),
        "projection width",
    )
    check(len(set().union(*map(set, data["ports"]))) == 112, "sensor overlap")
    for t in data["ticks"] + data["probes"]:
        check(abs(sum(t["spike_mass"]) - len(t["spikes"])) < 0.00001, "fractional activity")
        check(t["issued"] is None or t["issued"] in range(7), "effector index")
        check(t["active"] == len({i for _, i in t["spikes"]}), "recruitment")
        for label, dt in (("primary", 2001), ("secondary", 3001), ("prior", 1501)):
            check(
                t[label] == [i for u, i in t["spikes"] if u == dt and not 242 <= i < 256],
                "time slice",
            )
    check(not any(t["changes"] or t["limited"] for t in data["probes"]), "probe learning")
    if arm == "frozen":
        check(not any(t["changes"] or t["limited"] for t in data["ticks"]), "frozen mutation")


def row_summary(data, tables):
    validate(data)
    j = data["job"]
    a = data["anatomy"]
    n = j["n"]
    b = n - 14
    windows = data["ticks"]
    probes = data["probes"]
    ports = list(map(set, data["ports"]))
    full = [set(t["secondary"]) for t in probes[:7]]
    partial = [set(t["secondary"]) for t in probes[7:]]
    hold = 0
    for i, query in enumerate(partial):
        same, other, ok = classify(query, full, i)
        hold += ok
        tables["probes.csv.gz"].append(
            dict(
                j,
                channel=i,
                full_first=len(probes[i]["primary"]),
                full_second=len(full[i]),
                partial_first=len(probes[i + 7]["primary"]),
                partial_second=len(query),
                same=same,
                strongest=other,
                correct=ok,
            )
        )
    triggered = prior = 0
    last = None
    for i, t in enumerate(windows):
        hit = None
        if last is not None:
            values = [len(p.intersection(t["prior"])) for p in ports]
            target = values.pop(last)
            hit = int(target >= 4 and target > max(values))
            prior += hit
            triggered += 1
        tables["ticks.csv.gz"].append(
            dict(
                j,
                tick=i + 1,
                effect=last,
                action=t["issued"],
                prior_hit=hit,
                charge=t["charge"],
                pulses=t["pulses"],
                arrivals=t["arrivals"],
                active=t["active"],
                spikes=len(t["spikes"]),
                changes=t["changes"],
                limited=t["limited"],
            )
        )
        last = t["issued"]
    for i, m in enumerate(a["mass"]):
        tables["fields.csv"].append(
            dict(
                j,
                field=i,
                mass=m,
                live_spikes=sum(t["spike_mass"][i] for t in windows),
                assay_spikes=sum(t["spike_mass"][i] for t in probes),
                to_low=a["contacts"][i][0],
                to_center=a["contacts"][i][1],
                to_high=a["contacts"][i][2],
            )
        )
    total_spikes = sum(len(t["spikes"]) for t in windows)
    return dict(
        j,
        s=a["s"],
        edges_inner=a["interior"],
        k_inner=a["interior"] / b,
        inner_fraction=a["interior"] / (b * (b - 1)),
        mean_indegree=a["s"] / n,
        inner_min_with_copy=a["min_in"],
        inner_max_with_copy=a["max_in"],
        zero_in=a["zero_in"],
        zero_out=a["zero_out"],
        negative=a["negative"],
        local=a["local"],
        length=a["mean_length"],
        weight=a["weight_sum"],
        inhibitory_mass=a["negative_sum"],
        volume=data["scale"] ** 3,
        density=n / data["scale"] ** 3,
        projection=data["layers"],
        layout=a["layout_hash"],
        loop_spikes=total_spikes,
        loop_per_cell=total_spikes / n,
        loop_body_spikes=sum(sum(not 242 <= k < 256 for _, k in t["spikes"]) for t in windows),
        loop_activity=sum(t["active"] for t in windows) / (10 * n),
        loop_silent=sum(t["active"] == 0 for t in windows),
        loop_saturated=sum(t["active"] * 10 >= 9 * n for t in windows),
        arrivals=sum(t["arrivals"] for t in windows),
        changes=sum(t["changes"] for t in windows),
        limited=sum(t["limited"] for t in windows),
        issued=sum(t["issued"] is not None for t in windows),
        unique_actions=len({t["issued"] for t in windows if t["issued"] is not None}),
        effects=triggered,
        prior=prior,
        loop_sha=data["first_second"],
        probe_charge=sum(t["charge"] for t in probes),
        probe_pulses=sum(t["pulses"] for t in probes),
        full_first=sum(len(t["primary"]) for t in probes[:7]),
        partial_first=sum(len(t["primary"]) for t in probes[7:]),
        full_second=sum(map(len, full)),
        partial_second=sum(map(len, partial)),
        full_silent=full.count(set()),
        partial_silent=partial.count(set()),
        full_codes=len(set(map(frozenset, full))),
        partial_codes=len(set(map(frozenset, partial))),
        correct=hold,
    )


def compare(tables, fresh=False):
    rows = tables["sessions.csv"]
    base = {(r["n"], r["seed"], r["family"]): r for r in rows if r["arm"] == "base"}
    for r in rows:
        key = r["n"], r["seed"], r["family"]
        ref = base[key]
        arm = r["arm"]
        if arm == "base":
            continue
        if arm not in ("fixed", "fraction"):
            check(r["layout"] == ref["layout"], "changed graph")
        if arm not in ("split", "repeat"):
            check(r["probe_charge"] == ref["probe_charge"], "dose mismatch")
        if arm == "split":
            check(abs(r["probe_charge"] - ref["probe_charge"]) < 0.00001, "split charge")
        if arm == "repeat":
            check(
                abs(r["probe_charge"] - ref["probe_charge"] * r["projection"]) < 0.00001,
                "repeated charge",
            )
        tables["controls.csv"].append(
            {
                "n": r["n"],
                "seed": r["seed"],
                "family": r["family"],
                "arm": arm,
                "ds": r["s"] - ref["s"],
                "probe_charge_ratio": r["probe_charge"] / ref["probe_charge"],
                "spikes": r["loop_spikes"] - ref["loop_spikes"],
                "activity": r["loop_activity"] - ref["loop_activity"],
                "secondary": r["full_second"]
                + r["partial_second"]
                - ref["full_second"]
                - ref["partial_second"],
                "correct": r["correct"] - ref["correct"],
            }
        )
    networks, worlds = ((86201, 86202), (8621, 8622)) if fresh else (NETWORKS, WORLDS)
    for n in SIZES:
        group = [base[n, s, f] for s, f in product(networks, worlds) if (n, s, f) in base]
        if not group:
            continue
        costs = [
            t
            for t in tables["costs.csv"]
            if t["n"] == n
            and t["arm"] == "base"
            and t["seed"] in networks
            and t["stage"] != "repeat"
            and t["exit"] == 0
        ]
        tables["summary.csv"].append(
            {
                "n": n,
                "s": group[0]["s"],
                "sessions": len(group),
                "probes": 14 * len(group),
                "pairs": 7 * len(group),
                "first": sum(r["full_first"] + r["partial_first"] for r in group),
                "second": sum(r["full_second"] + r["partial_second"] for r in group),
                "silent": sum(r["full_silent"] + r["partial_silent"] for r in group),
                "correct": sum(r["correct"] for r in group),
                "min_correct": min(r["correct"] for r in group),
                "max_correct": max(r["correct"] for r in group),
                "median_live_spikes": median(r["loop_spikes"] for r in group),
                "median_live_activity": median(r["loop_activity"] for r in group),
                "median_changes": median(r["changes"] for r in group),
                "max_kib": max(t["peak_kib"] for t in costs),
                "wall_us": median(t["wall_us"] for t in costs),
                "cpu_us": median(t["cpu_us"] for t in costs),
                "build_us": median(t["build_us"] for t in costs),
                "loop_us": median(t["loop_us"] for t in costs),
                "assay_us": median(t["assay_us"] for t in costs),
                "uniform_bound_16": ideal_bound(n - 14, 64, 16),
                "uniform_bound_12": ideal_bound(n - 14, 64, 12),
            }
        )


def analyze(root, out, fresh=False):
    prefix = "fresh_" if fresh else ""
    out.mkdir(exist_ok=True, parents=True)
    records = {}
    tables = defaultdict(list)
    source = None
    for stage in ("fresh",) if fresh else ("ladder", "controls", "repeat"):
        specs = jobs() if fresh else design(stage)
        config = lab.load(root / stage / "manifest.json.gz")
        check(config["jobs"] == specs, "changed plan")
        if not source:
            source = config
        check(config["binary"] == source["binary"], "different executable")
        lab.save(out / (stage + ".json.gz"), config)
        failures = lab.load(root / stage / "failures.json")
        for key, j in specs.items():
            rec = get(root, stage, j)
            cost = rec["cost"]
            check((key in failures) == bool(cost.get("reason")), "unexplained missing row")
            fields = (
                "exit",
                "wall_us",
                "cpu_us",
                "peak_kib",
                "build_us",
                "loop_us",
                "assay_us",
                "reason",
            )
            tables["costs.csv"].append(
                dict(j, stage=stage, sha=rec.get("sha"), **{f: cost.get(f) for f in fields})
            )
            if cost.get("reason"):
                continue
            data = rec["data"]
            if stage == "repeat":
                check(records[key] == data, "replay mismatch")
                continue
            if j["seed"] == 85101:
                check_anchor(data)
            records[key] = data
            tables["sessions.csv"].append(row_summary(data, tables))
    compare(tables, fresh)
    lab.save(out / (prefix + "raw.json.gz"), records)
    write_tables(out, tables, prefix)
    lab.save(out / "analysis.json", {f.name: checksum(f) for f in HERE.glob("*.py")})
    print(*tables["summary.csv"], sep="\n")


def write_tables(out, tables, prefix=""):
    for file, rows in tables.items():
        write(out, prefix + file, rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    analyze(args.raw, args.out)
    analyze(args.raw, args.out, True)
