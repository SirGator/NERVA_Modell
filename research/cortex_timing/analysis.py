"""Verify LR-0090-F anatomy and locate coding changes across electrical stages."""

import argparse
import gzip
from collections import defaultdict
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from representation_capacity.analysis import accuracy, code
from selectivity.tables import write
from temporal_access.study import checksum

from .study import ANCHOR, HERE, LAB, SEEDS, design

DEST = HERE / "results"
ARMS = (
    "baseline",
    "tau_half",
    "tau_double",
    "delay_flat",
    "delay_lane",
    "inhibition_half",
    "inhibition_double",
)


def metrics(refs, probes):
    correct, clear = accuracy(refs, probes)
    return {
        "n": len(probes),
        "correct": correct,
        "clear": clear,
        "active": sum(bool(x) for x in probes),
        "codes": len({tuple(sorted(x.items())) for x in probes}),
        "mean_nonzero": mean(map(len, probes)),
    }


def field(sample, kind):
    pairs = sample[kind]
    check(
        all(0 <= t <= 120 and 0 <= v < 96 and y > 0 for t, v, y in pairs),
        "invalid sample bin",
    )
    values = {(t, v): y for t, v, y in pairs}
    check(len(values) == len(pairs), "sample bins not aggregated")
    return values


def extract(stage, root):
    manifest = runner.load(root / "manifest.json.gz")
    check(manifest["stage"] == stage, "wrong study")
    return {
        "manifest": manifest,
        "records": [
            runner.load(root / f"{seed}-{family}.json.gz")
            for seed, family in design(stage)
        ],
    }


def measure(record, stage):
    r = record["result"]
    check(
        record["cost"]["exit"] == 0 and runner.digest(r) == record["sha"],
        "damaged native record",
    )
    check(record["matched_anchor"] == (stage == "anchor"), "anchor was not checked")
    check((r["cells"], r["contacts"]) == (880, 9_696), "changed anatomical budget")
    weights = ("initial", "trained") if stage == "confirm" else ("initial",)
    check(
        [(a["weights"], a["regime"]) for a in r["arms"]]
        == [(w, m) for w in weights for m in ARMS],
        "wrong intervention matrix",
    )
    tags = {k: record[k] for k in ("seed", "family")}
    outcomes = []
    inventory = []
    for mode in ("counts", "temporal"):
        x, y = (
            [code(t, mode) for t in r[ref]]
            for ref in ("receiver_refs", "receiver_probes")
        )
        outcomes.append(
            {
                **tags,
                "weights": "input",
                "regime": "input",
                "code": f"receiver_{mode}",
                **metrics(x, y),
            }
        )

    original = {}
    for a in r["arms"]:
        regime, weight = a["regime"], a["weights"]
        keys = {**tags, "regime": regime, "weights": weight}
        inv = a["revision"]
        samples = a["references"] + a["probes"]
        check(len(a["references"]) == len(a["probes"]) == 4, "wrong episode count")
        check(
            inv["pairs"] == r["arms"][0]["revision"]["pairs"],
            "changed contact endpoints",
        )
        check(
            inv["active"] == 9696 and inv["excitation_changed"] == 0,
            "changed signed contact budget",
        )
        for i, sample in enumerate(samples):
            check(
                all(0 <= t <= 30_000 and 0 <= v < 96 for t, v in sample["spikes"]),
                "spike outside aperture",
            )
            sig = (sample["afferent_count"], sample["charge"], sample["afferent_hash"])
            base = original.setdefault((weight, i), sig)
            check(
                base[0] == sig[0] and abs(base[1] - sig[1]) < 1e-7,
                "afferent dose changed",
            )
            if not regime.startswith("delay_"):
                check(base[2] == sig[2], "afferent timing changed by other factor")
        inventory.append(
            {
                **keys,
                **inv,
                "training_changes": r["changed_weights"] if weight == "trained" else 0,
                "mean_excitation": mean(s["charge"] for s in a["probes"]),
                "mean_inhibition": mean(s["inhibitory_charge"] for s in a["probes"]),
                "mean_spikes": mean(len(s["spikes"]) for s in a["probes"]),
            }
        )
        for kind in ("current", "voltage"):
            x, y = (
                [field(sample, kind) for sample in a[ref]]
                for ref in ("references", "probes")
            )
            outcomes.append({**keys, "code": kind, **metrics(x, y)})
        for mode in ("counts", "temporal"):
            x, y = (
                [code(sample["spikes"], mode) for sample in a[ref]]
                for ref in ("references", "probes")
            )
            outcomes.append({**keys, "code": f"spikes_{mode}", **metrics(x, y)})
    return outcomes, inventory


def effects(batches):
    rows = []
    for (weight, regime, kind), group in sorted(batches.items()):
        if weight == "input" or regime == "baseline":
            continue
        ref = batches[weight, "baseline", kind]
        values = {}
        for m in ("correct", "clear", "active", "codes"):

            def value(r, metric=m):
                return r[metric] if metric == "codes" else r[metric] / r["n"]

            values[m] = interval(crossed(group, value) - crossed(ref, value))
        total = sum(r["n"] for r in group)
        score = sum(r["correct"] for r in group) / total
        passes = (
            values["correct"]["mean"] >= 0.1
            and values["correct"]["low"] > 0
            and values["active"]["low"] >= -0.05
        )
        for metric, val in values.items():
            rows.append(
                {
                    "weights": weight,
                    "regime": regime,
                    "code": kind,
                    "metric": metric,
                    **val,
                    "effect_pass": passes if metric == "correct" else None,
                    "absolute_pass": passes and score >= 0.50
                    if metric == "correct"
                    else None,
                }
            )
    return rows


def summarize(data):
    meta = data["manifest"]
    stage = meta["stage"]
    for path, digest in meta["source"].items():
        check(checksum(LAB.parents[1] / path) == digest, f"source changed: {path}")
    if stage == "anchor":
        check(meta["anchor"] == checksum(ANCHOR), "historical archive changed")
    records = data["records"]
    check(
        [(r["seed"], r["family"]) for r in records] == list(design(stage)),
        "missing paired records",
    )
    sessions, inventories = [], []
    cohorts = defaultdict(list)
    for r in records:
        rows, audit = measure(r, stage)
        sessions.extend(rows)
        inventories.extend(audit)
        for row in rows:
            cohorts[row["weights"], row["regime"], row["code"]].append(row)
    groups = []
    for (weight, regime, kind), group in sorted(cohorts.items()):
        groups.append(
            {
                "weights": weight,
                "regime": regime,
                "code": kind,
                "sessions": len(group),
                **{
                    k: sum(q[k] for q in group)
                    for k in ("n", "correct", "clear", "active")
                },
                **{k: mean(q[k] for q in group) for k in ("codes", "mean_nonzero")},
            }
        )
    tables = {"groups": groups, "sessions": sessions, "inventory": inventories}
    if stage == "confirm":
        tables["effects"] = effects(cohorts)
    return tables


def select(groups):
    candidates = {
        r["regime"]: r
        for r in groups
        if r["weights"] == "initial" and r["code"] == "spikes_temporal"
    }
    limit = candidates["baseline"]["active"] / candidates["baseline"]["n"] - 0.05
    valid = [
        k
        for k in ARMS[1:]
        if candidates[k]["active"] / candidates[k]["n"] >= max(0.8, limit)
    ]
    if valid:
        choice = max(valid, key=lambda a: candidates[a]["correct"])
    else:
        choice = max(ARMS[1:], key=lambda a: candidates[a]["active"])
    selected = candidates[choice]
    return {
        "regime": choice,
        "meets_activity": bool(valid),
        "correct": selected["correct"],
        "active": selected["active"],
        "n": selected["n"],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=SEEDS)
    p.add_argument("--ingest", type=Path)
    p.add_argument("--replay", type=Path)
    args = p.parse_args()
    dest = DEST / args.stage
    archive = dest / "observations.json.gz"
    selected = DEST / "selection.json"
    if args.ingest:
        data = extract(args.stage, args.ingest)
        tables = summarize(data)
        dest.mkdir(parents=True, exist_ok=False)
        tmp = archive.with_suffix(".part")
        tmp.write_bytes(gzip.compress(runner.encode(data), compresslevel=9, mtime=0))
        tmp.replace(archive)
        for key, rows in tables.items():
            write(dest / f"{key}.csv", rows)
        if args.stage == "screen":
            check(not selected.exists(), "selection already fixed")
            runner.save(selected, select(tables["groups"]))
    data = runner.load(archive)
    tables = summarize(data)
    with TemporaryDirectory() as tmp:
        for key, rows in tables.items():
            f = Path(tmp) / f"{key}.csv"
            write(f, rows)
            check(f.read_bytes() == (dest / f.name).read_bytes(), "changed table")
    if args.stage == "screen":
        choice = runner.load(selected)
        check(choice == select(tables["groups"]), "selection changed")
        print("Selection locked", choice)
    elif args.stage == "confirm":
        choice = runner.load(selected)
        check(
            choice == data["manifest"]["selection"],
            "confirmation did not use frozen selection",
        )
        print(
            "Primary",
            next(
                x
                for x in tables["effects"]
                if (x["weights"], x["regime"], x["code"], x["metric"])
                == ("initial", choice["regime"], "spikes_temporal", "correct")
            ),
        )
    if args.replay:
        replay = extract(args.stage, args.replay)
        summarize(replay)
        signature = lambda x: [(r["inputs"], r["sha"]) for r in x["records"]]
        check(signature(data) == signature(replay), "native replay changed")
        print(len(data["records"]), "exact native replays")
    print(args.stage, len(data["records"]), "paired records")


if __name__ == "__main__":
    main()
