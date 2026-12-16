"""Verify the paired LR-0090-C evidence and calculate external readout metrics."""

import argparse
import itertools
from collections import defaultdict
from math import sqrt
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

from .study import DOSES, HERE, LAB, design

RESULTS = HERE / "results"
LEARNERS = 24
POLICIES = ("frozen", "stdp", "shuffled", "competition")
METRICS = (
    "correct",
    "cut",
    "signal",
    "active",
    "recruited",
    "spikes",
    "blank",
    "own_overlap",
    "rival_overlap",
    "exclusive",
    "usable",
)


def audit(row, stage):
    results = row["result"]
    check(row["cost"]["exit"] == 0, "native run failed")
    check(runner.digest(results) == row["sha"], "archive changed")
    check(
        (results["cells"], results["contacts"], results["learners"], results["frames"])
        == (1276, 12792, LEARNERS, 64),
        "invalid network dimensions or exposure",
    )
    arms = results["arms"]
    check(
        [arm["name"] for arm in arms]
        == list(POLICIES if stage == "confirm" else POLICIES[:1]),
        "missing arm",
    )
    before = {}
    for arm in arms:
        check(arm["active_contacts"] == results["contacts"], "lost active contacts")
        if arm["name"] == "frozen":
            check(arm["changed_weights"] == 0, "control learned")
        if arm["name"] == "competition":
            check(arm["maximum_mass_change"] <= 1e-5, "input budget drift")
        check([c["crowded"] for c in arm["conditions"]] == [False, True], "conditions")
        for condition in arm["conditions"]:
            r, p = condition["references"], condition["probes"]
            n = 4 if row["kind"] == "raster" else 6
            check(len(r) == len(p) == n, "unexpected response count")
            for idx, x in enumerate([condition["blank"], *r, *p]):
                sig = (
                    x["sensor_hash"],
                    x["receiver_hash"],
                    x["receiver_count"],
                )
                check(
                    before.setdefault((condition["crowded"], idx), sig) == sig,
                    "changed sensor or relay spikes",
                )
                check(
                    all(
                        0 <= t < 12_000 and 0 <= i < LEARNERS for t, i in x["ensemble"]
                    ),
                    "invalid spike window",
                )


def extract(stage, source):
    manifest = runner.load(source / "manifest.json.gz")
    check(manifest["stage"] == stage, "wrong campaign")
    choice = manifest["decision"]
    records = []
    for kind, seed, family, dose in design(stage, choice and choice["dose"]):
        row = runner.load(source / f"{kind}-{seed}-{family}-{dose}.json.gz")
        records.append(row)
    return {"manifest": manifest, "records": records}


def counter(observation):
    bins = [0] * LEARNERS
    for _, i in observation["ensemble"]:
        bins[i] += 1
    return bins


def cosine(a, b):
    scale = sqrt(sum(x * x for x in a) * sum(y * y for y in b))
    return sum(x * y for x, y in zip(a, b, strict=True)) / scale if scale else None


def overlap(a, b):
    return len(a & b) / len(a | b) if a or b else 0


def cells(counts):
    return {i for i, n in enumerate(counts) if n}


def measurements(condition):
    blank = counter(condition["blank"])
    refs = [counter(p) for p in condition["references"]]
    ref_cells = list(map(cells, refs))
    usable_bank = all(r != blank and any(r) for r in refs)
    for idx, outcome in enumerate(condition["probes"]):
        v = counter(outcome)
        activated = cells(v)
        rivals = [r for i, r in enumerate(ref_cells) if i != idx]
        others = set.union(*rivals)
        r = ref_cells[idx]
        signal = v != blank and bool(activated)
        usable = int(usable_bank and signal)
        margin, correct, cut = None, 0, 0
        if usable:
            own = cosine(v, refs[idx])
            rival = max(cosine(v, p) for i, p in enumerate(refs) if i != idx)
            margin = own - rival
            correct = int(margin > 1e-6)
            cut = int(own >= 0.85 > rival)
        yield {
            "scene": idx,
            "correct": correct,
            "cut": cut,
            "signal": int(signal),
            "active": int(bool(activated)),
            "recruited": len(activated),
            "spikes": sum(v),
            "blank": sum(blank),
            "own_overlap": overlap(activated, r),
            "rival_overlap": max(overlap(activated, p) for p in rivals),
            "exclusive": len((activated & r) - others),
            "usable": usable,
            "margin": margin,
        }


def screen_decision(groups):
    ranking = []
    for d in DOSES:
        conditions = [r for r in groups if r["dose"] == d]
        check(len(conditions) == 2, "wrong pilot coverage")
        floor = min(r["signal"] for r in conditions)
        peak = max(r["recruited"] for r in conditions) / LEARNERS
        passes = floor >= 0.8 and peak <= 0.8
        ranking.append((d, floor, peak, passes))
    viable = [x for x in ranking if x[3]]
    d, signal, peak, passed = (
        min(viable, key=lambda x: x[0])
        if viable
        else max(ranking, key=lambda x: (x[1], -x[0]))
    )
    return {"dose": d, "signal": signal, "recruited": peak, "pilot_passed": passed}


def summarize(data):
    meta = data["manifest"]
    stage, selection = meta["stage"], meta["decision"]
    for f, digest in meta["source"].items():
        check(checksum(LAB.parents[1] / f) == digest, "changed study source: " + f)
    rows = data["records"]
    keys = ("kind", "seed", "family", "dose")
    check(
        [tuple(row[k] for k in keys) for row in rows]
        == list(design(stage, selection and selection["dose"])),
        "wrong measurements",
    )
    trials = []
    sessions = []
    weights = []
    cohorts = defaultdict(list)
    for row in rows:
        audit(row, stage)
        identity = {k: row[k] for k in keys}
        for arm in row["result"]["arms"]:
            case = {**identity, "arm": arm["name"]}
            weights.append(
                {**case, **{k: v for k, v in arm.items() if k != "conditions"}}
            )
            for c in arm["conditions"]:
                identity_c = {**case, "crowded": c["crowded"]}
                probes = list(measurements(c))
                trials.extend({**identity_c, **p} for p in probes)
                metrics = {m: mean(p[m] for p in probes) for m in METRICS}
                item = {**identity_c, "n": len(probes), **metrics}
                sessions.append(item)
                g = (row["kind"], row["dose"], arm["name"], c["crowded"])
                cohorts[g].append(item)

    groups = []
    for (kind, dose, arm, crowded), cases in sorted(cohorts.items()):
        group = {
            "kind": kind,
            "dose": dose,
            "arm": arm,
            "crowded": crowded,
            "sessions": len(cases),
            "probes": sum(x["n"] for x in cases),
        }
        groups.append({**group, **{m: mean(x[m] for x in cases) for m in METRICS}})

    result = {
        "groups": groups,
        "trials": trials,
        "sessions": sessions,
        "weights": weights,
    }
    if stage == "confirm":
        effects, gates = [], []
        d = selection["dose"]
        for kind in sorted({x["kind"] for x in groups}):
            scores = {}
            for ref, crowded, metric in itertools.product(
                POLICIES[:3],
                (False, True),
                ("correct", "signal", "cut", "own_overlap", "rival_overlap"),
            ):
                a = cohorts[kind, d, "competition", crowded]
                b = cohorts[kind, d, ref, crowded]
                values = interval(
                    crossed(a, lambda x, k=metric: x[k])
                    - crossed(b, lambda x, k=metric: x[k])
                )
                scores[ref, crowded, metric] = values
                effects.append(
                    {
                        "kind": kind,
                        "reference": ref,
                        "crowded": crowded,
                        "metric": metric,
                        **values,
                    }
                )
            a = cohorts[kind, d, "competition", True]
            gain = scores["frozen", True, "correct"]
            protected = all(
                scores["frozen", crowded, "signal"]["low"] >= -0.05
                for crowded in (False, True)
            )
            access = mean(x["signal"] for x in a)
            gates.append(
                {
                    "kind": kind,
                    "gain": gain["mean"],
                    "gain_low": gain["low"],
                    "signal": access,
                    "preserved": protected,
                    "pass": gain["mean"] >= 0.10
                    and gain["low"] > 0
                    and access >= 0.80
                    and protected,
                    "shuffled_gain": scores["shuffled", True, "correct"]["mean"],
                    "shuffled_low": scores["shuffled", True, "correct"]["low"],
                }
            )
        result.update(effects=effects, gates=gates)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("screen", "confirm"))
    parser.add_argument("--ingest", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    directory = RESULTS / args.stage
    archive = directory / "observations.json.gz"
    choice_path = RESULTS / "selection.json"
    if args.ingest:
        observed = extract(args.stage, args.ingest)
        tables = summarize(observed)
        directory.mkdir(parents=True, exist_ok=False)
        runner.save(archive, observed)
        for k, rows in tables.items():
            write(directory / (k + ".csv"), rows)
        if args.stage == "screen":
            check(not choice_path.exists(), "selection already locked")
            runner.save(choice_path, screen_decision(tables["groups"]))
    data = runner.load(archive)
    tables = summarize(data)
    with TemporaryDirectory() as tmp:
        for k, rows in tables.items():
            testpath = Path(tmp) / (k + ".csv")
            write(testpath, rows)
            check(
                testpath.read_bytes() == (directory / testpath.name).read_bytes(),
                "changed table",
            )
    choice = runner.load(choice_path)
    if args.stage == "screen":
        check(choice == screen_decision(tables["groups"]), "pilot selection mismatch")
        print("Selection locked", choice)
    else:
        check(choice == data["manifest"]["decision"], "confirmation selection mismatch")
        print("Gates", tables["gates"])
    if args.replay:
        replay = extract(args.stage, args.replay)
        summarize(replay)
        reduced = lambda x: [
            {k: v for k, v in r.items() if k != "cost"} for r in x["records"]
        ]
        check(reduced(data) == reduced(replay), "native replay changed")
        print(len(data["records"]), "exact native replays")


if __name__ == "__main__":
    main()
