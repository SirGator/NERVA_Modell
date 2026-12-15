"""Audit the complete factorial design, then estimate paired outcomes by start axes."""

import argparse
import csv
import gzip
import io
from collections import defaultdict
from pathlib import Path
from statistics import mean

from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, interval
from temporal_access.study import checksum

from . import ceiling, endpoints, exploration
from .host import HERE
from .study import ARMS, LONG, SERIES, STAGES, check, design, get


def write(folder, name, rows):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data = f.getvalue().encode()
    if name.endswith(".gz"):
        data = gzip.compress(data, 6, mtime=0)
    (folder / name).write_bytes(data)


def compare(stage, groups, seq, tables):
    joint = groups["joint"]
    pairs = []
    for row in joint:
        s, f = row["seed"], row["family"]
        m = endpoints.matched(seq[s, f, "joint"], seq[s, f, "frozen"])
        together = m["diverse"] * row["motor_pass"] * row["stable_activity"] * row["visual_pass"]
        pairs.append(dict(series=stage, seed=s, family=f, **m, together=together))
    tables["pairs.csv"].extend(pairs)
    effects = tables["effects.csv"]

    def contrast(name, arm, a, b):
        d, lo, hi = interval(a - b)
        effects.append(
            {
                "series": stage,
                "metric": name,
                "control": arm,
                "sessions": a.size,
                "joint": a.mean(),
                "reference": b.mean(),
                "difference": d,
                "low": lo,
                "high": hi,
            }
        )
        return d, lo

    motor_ok = True
    for arm in ARMS[1:]:
        control = groups[arm]
        for metric in (
            "motor_pass",
            "stable_activity",
            "visual_pass",
            "visual_change",
            "visual_transfer",
            "learned",
            "retained",
            "fresh",
            "end",
            "actions",
            "spikes_per_cell_s",
        ):

            def measure(row, k=metric):
                if k == "visual_change":
                    return (row["visual_end"] - row["visual_pre"]) / 7
                return row[k]

            d, lo = contrast(metric, arm, crossed(joint, measure), crossed(control, measure))
            if metric == "motor_pass" and arm in ("frozen", "shuffle"):
                motor_ok &= d >= 0.25 and lo > 0
    d, _ = contrast(
        "cut_end",
        "cut",
        crossed(joint, lambda r: r["end"] / 7),
        crossed(joint, lambda r: r["cut_end"] / 7),
    )
    diversity_ok = True
    for arm in ("frozen", "iid"):
        _, lo = contrast(
            "diversity",
            arm,
            crossed(pairs, lambda r: r["diversity"]),
            crossed(pairs, lambda r, arm=arm: r[arm + "_diversity"]),
        )
        diversity_ok &= lo > 0
    contrast(
        "types",
        "frozen",
        crossed(pairs, lambda r: r["types"]),
        crossed(pairs, lambda r: r["frozen_types"]),
    )
    count = sum(p["together"] for p in pairs)
    tables["gates.csv"].append(
        {
            "series": stage,
            "n": len(joint),
            "activity": sum(r["stable_activity"] for r in joint),
            "visual": sum(r["visual_pass"] for r in joint),
            "motor": sum(r["motor_pass"] for r in joint),
            "diverse": sum(r["diverse"] for r in pairs),
            "together": count,
            "control_motor": int(motor_ok),
            "control_diversity": int(diversity_ok),
            "copy_dependence": int(d >= 0.25),
            "passed": int(count >= 6 and motor_ok and diversity_ok and d >= 0.25),
        }
    )


def stage_metrics(stage, records, tables):
    groups = defaultdict(list)
    seq = {}
    layouts = {}
    for name, spec in design(stage).items():
        r = records[name]
        key = {"series": stage, "seed": spec["seed"], "family": spec["family"], "arm": spec["arm"]}
        check(all(r[k] == v for k, v in spec.items()), name + " specification")
        anatomy = r["ports"]
        check(layouts.setdefault(spec["family"], anatomy) == anatomy, "changed receptor placement")
        row = endpoints.session(r, key, tables)
        row["output_sha"] = lab.digest(r)
        groups[spec["arm"]].append(row)
        seq[spec["seed"], spec["family"], spec["arm"]] = endpoints.actions(r["windows"])
        tables["sessions.csv"].append(row)
    for arm, rows in groups.items():
        total = {
            k: sum(r[k] for r in rows)
            for k in (
                "actions",
                "waits",
                "silent",
                "saturated",
                "spikes",
                "changes",
                "growth",
                "limited",
                "stable_activity",
                "visual_pass",
                "visual_pre",
                "visual_end",
                "visual_transfer",
                "visual_same",
                "motor_pass",
                "learned",
                "retained",
                "fresh",
                "pre",
                "end",
                "cut_end",
            )
        }
        tables["summary.csv"].append(
            dict(
                series=stage,
                arm=arm,
                n=len(rows),
                ticks=sum(r["seconds"] * 10 for r in rows),
                channels=7 * len(rows),
                average_pair_types=mean(r["pair_types"] for r in rows),
                **total,
            )
        )
    exploration.by_stage(stage, records, tables)
    if stage in SERIES:
        compare(stage, groups, seq, tables)
        ceiling.summarize(stage, records, tables)


def collect(root, out):
    out.mkdir(exist_ok=True, parents=True)
    tables = defaultdict(list)
    allprobes = {}
    prev = None
    for stage in STAGES:
        source = root / stage
        if stage in LONG and not source.exists():
            continue
        manifest = lab.load(source / "manifest.json.gz")
        check(manifest["jobs"] == design(stage) and manifest["stage"] == stage, "invalid manifest")
        check(not lab.load(source / "failures.json"), "failed stage")
        records = {}
        for name, job in design(stage).items():
            rec = get(source, name, job)
            records[name] = r = rec["result"]
            tables["costs.csv"].append(dict(series=stage, **job, **rec["cost"]))
            allprobes[stage + "/" + name] = {k: v for k, v in r.items() if k != "windows"}
            if stage in LONG:
                if prev:
                    check(r["windows"][: len(prev)] == prev, "continuation prefix differs")
                prev = r["windows"]
        lab.save(out / (stage + ".json.gz"), manifest)
        stage_metrics(stage, records, tables)
    lab.save(out / "probes.json.gz", allprobes)
    for name, rows in tables.items():
        write(out, name, rows)
    lab.save(out / "analysis.json", {p.name: checksum(p) for p in HERE.glob("*.py")})
    print(tables["gates.csv"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("tables", type=Path)
    args = parser.parse_args()
    collect(args.raw, args.tables)


if __name__ == "__main__":
    main()
