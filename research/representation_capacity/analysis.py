"""Separate available, observed, stable, and decodable response codes."""

import argparse
import itertools
from collections import Counter, defaultdict
from math import sqrt
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

from .study import CASES, HERE, LAB, MASSES, design, material

RESULTS = HERE / "results"
STAGES = ("sensor", "relay", "receiver")
MODES = ("cells", "counts", "temporal")
KEYS = ("name", "seed", "family", "mass")
PAIRS = {
    "mass_coarse": (("coarse", "C"), ("coarse", "A")),
    "mass_fine": (("fine", "D"), ("fine", "B")),
    "copies_24": (("copy", "B"), ("coarse", "A")),
    "copies_96": (("copy", "D"), ("coarse", "C")),
    "fine_24": (("fine", "B"), ("coarse", "A")),
    "fine_96": (("fine", "D"), ("coarse", "C")),
    "subcells_24": (("fine", "B"), ("copy", "B")),
    "subcells_96": (("fine", "D"), ("copy", "D")),
    "detail_only_24": (("detail_fine", "B"), ("detail_coarse", "A")),
    "detail_only_96": (("detail_fine", "D"), ("detail_coarse", "C")),
    "local_layout": (("fine", "E"), ("fine", "D")),
    "degree_matched_24": (("fine", "B_fixed_degree"), ("coarse", "A")),
    "degree_matched_96": (("fine", "D_fixed_degree"), ("coarse", "C")),
    "fixed_projection": (("coarse", "C_fixed_total"), ("coarse", "A")),
    "dense_reference": (("coarse", "A_dense"), ("coarse", "A")),
    "train_timing": (("timing", "E"), ("fine", "E")),
    "train_variety": (("variety", "E"), ("fine", "E")),
    "train_combined": (("stream", "F"), ("fine", "E")),
    "mass_stream": (("stream", "G"), ("stream", "F")),
}


def code(spikes, mode):
    if mode == "temporal":
        return Counter((t // 250, a) for t, a in spikes)
    if mode == "counts":
        return Counter(a for _, a in spikes)
    return {a: 1 for _, a in spikes}


def cosine(a, b):
    scale = sqrt(sum(x * x for x in a.values()) * sum(y * y for y in b.values()))
    return sum(v * b.get(k, 0) for k, v in a.items()) / scale if scale else None


def accuracy(refs, probes):
    usable = all(refs)
    correct = 0
    clear = 0
    for i, p in enumerate(probes):
        if not usable or not p:
            continue
        scores = [cosine(p, r) for r in refs]
        own = scores[i]
        rival = max(v for j, v in enumerate(scores) if j != i)
        correct += own - rival > 1e-6
        clear += own >= 0.85 > rival
    return correct, clear


def measures(refs, probes, width, tags):
    for mode in MODES:
        refs_code = [code(s, mode) for s in refs]
        probes_code = [code(s, mode) for s in probes]
        correct, clear = accuracy(refs_code, probes_code)
        yield {
            **tags,
            "mode": mode,
            "probes": len(probes),
            "reference_codes": len({tuple(sorted(x.items())) for x in refs_code}),
            "probe_codes": len({tuple(sorted(x.items())) for x in probes_code}),
            "assigned": correct,
            "clear": clear,
            "active": sum(bool(r) for r in probes),
            "recruitment": mean(len({a for _, a in s}) / width for s in probes),
            "mean_spikes": mean(len(s) for s in probes),
        }


def verify_trace(events, width, limit):
    check(events == sorted(events), "unstable event order")
    check(
        all(0 <= t <= limit and 0 <= i < width for t, i in events),
        "invalid observation",
    )


def extract(stage, source):
    manifest = runner.load(source / "manifest.json.gz")
    check(manifest["stage"] == stage, "wrong campaign")
    choice = manifest["selection"]
    assignments = design(stage, choice and choice["mass"])
    return {
        "manifest": manifest,
        "records": [
            runner.load(source / f"{name}-{seed}-{family}-{mass}.json.gz")
            for name, seed, family, mass in assignments
        ],
    }


def rows_for_record(row, stage):
    native = row["result"]
    label = {k: row[k] for k in KEYS}
    settings = material(row["name"], row["family"])
    settings.update(learn=stage == "confirm", mass_tenths=row["mass"])
    check(row["inputs"] == runner.digest(settings), "stimulus hash changed")
    check(
        row["cost"]["exit"] == 0 and row["sha"] == runner.digest(native),
        "invalid result",
    )
    width, _, _, period, _, planned = CASES[row["name"]]
    check(
        (
            native["width"],
            native["training_period"],
            native["input_frames"],
            native["mass_tenths"],
        )
        == (width, period, 64, row["mass"]),
        "incorrect scope",
    )
    sense = native["frontend"]
    n = len(settings["probes"])
    dim = 6 * width * 8
    check(sense["probe_lengths"] == [30_000] * n, "probe sizes changed")
    check(
        sense["input_spikes"]
        == [sum(map(len, e)) for e in settings["references"] + settings["probes"]],
        "applied pulse count mismatch",
    )
    for halves in (sense["references"], sense["probes"]):
        check(
            len(halves) == n and all(len(x) == 3 for x in halves),
            "missing signal stages",
        )
        for observed in halves:
            for trace in observed:
                verify_trace(trace, dim, 30_000)
    measures_out = []
    for i, stage_name in enumerate(STAGES):
        observed = [
            [entry[i] for entry in sense[half]] for half in ("references", "probes")
        ]
        tags = {**label, "stage": stage_name, "shape": "front", "arm": "frozen"}
        measures_out.extend(measures(*observed, dim, tags))
    inventories = []
    check(
        [x["shape"] for x in native["configurations"]] == list(planned),
        "changed batches",
    )
    for cfg in native["configurations"]:
        shape = cfg["shape"]
        count = shape["cells"]
        degree = shape["coarse_degree"] * (
            width // 8 if not shape["matched_degree"] else 1
        )
        arms = cfg["arms"]
        check(
            [x["name"] for x in arms]
            == (["frozen", "plastic"] if stage == "confirm" else ["frozen"]),
            "lost arm",
        )
        for arm in arms:
            details = arm["inventory"]
            tags = {**label, "shape": shape["name"], "arm": arm["name"]}
            check(
                (
                    details["cells"],
                    details["projection"],
                    details["contacts"],
                    details["stimulated_degree"],
                )
                == (
                    dim + count + count // 6,
                    count * degree,
                    count * (degree + 5),
                    degree,
                ),
                "contact or cell inventory mismatch",
            )
            check(
                details["wiring"] == arms[0]["inventory"]["wiring"],
                "plasticity changed topology",
            )
            if arm["name"] == "frozen":
                target_mass = row["mass"] / 10 * min(48, shape["coarse_degree"]) / 48
                check(arm["changed_weights"] == 0, "control learned")
                check(
                    all(
                        abs(x - target_mass) <= 0.0001
                        for x in details["projected_mass"]
                    ),
                    "unmatched initial mass",
                )
            for test in (arm["references"], arm["probes"]):
                check(len(test) == n, "test count mismatch")
                for trace in test:
                    verify_trace(trace, count, 30_000)
            inventories.append(
                {**tags, "cortex": count, **details, "changed": arm["changed_weights"]}
            )
            measures_out.extend(
                measures(
                    arm["references"], arm["probes"], count, {**tags, "stage": "cortex"}
                )
            )
    return measures_out, inventories


def choose(groups):
    primary = [
        r
        for r in groups
        if r["stage"] == "cortex" and r["mode"] == "counts" and r["shape"] in "ABCDE"
    ]
    choices = []
    for mass in MASSES:
        candidates = [r for r in primary if r["mass"] == mass]
        check(len(candidates) == 5, "incomplete pilot anatomy")
        floor = min(r["active"] / r["probes"] for r in candidates)
        peak = max(r["recruitment"] for r in candidates)
        choices.append(
            {
                "mass": mass,
                "min_activity": floor,
                "max_recruitment": peak,
                "passed": floor >= 0.80 and peak <= 0.85,
            }
        )
    good = [x for x in choices if x["passed"]]
    if good:
        return good[0]
    safe = [x for x in choices if x["max_recruitment"] <= 0.85]
    return (
        max(safe, key=lambda x: (x["min_activity"], -x["mass"])) if safe else choices[0]
    )


def effects(cases):
    output = []
    for name, (live, ref) in PAIRS.items():
        for arm, mode in itertools.product(("frozen", "plastic"), MODES):
            a = cases[live[0], live[1], arm, "cortex", mode]
            b = cases[ref[0], ref[1], arm, "cortex", mode]
            point = {"contrast": name, "arm": arm, "mode": mode}
            values = {}
            for metric in (
                "assigned",
                "active",
                "recruitment",
                "probe_codes",
                "mean_spikes",
            ):

                def value(x, k=metric):
                    return x[k] / x["probes"] if k in ("assigned", "active") else x[k]

                values[metric] = interval(crossed(a, value) - crossed(b, value))
            confirmed = (
                values["assigned"]["mean"] >= 0.10
                and values["assigned"]["low"] > 0.0
                and values["active"]["low"] >= -0.05
            )
            for metric, effect in values.items():
                output.append(
                    {
                        **point,
                        "metric": metric,
                        **effect,
                        "passes": confirmed if metric == "assigned" else None,
                    }
                )
    return output


def summary(data):
    meta = data["manifest"]
    stage, choice = meta["stage"], meta["selection"]
    for rel, sha in meta["source"].items():
        check(checksum(LAB.parents[1] / rel) == sha, "study source changed: " + rel)
    records = data["records"]
    check(
        [tuple(r[k] for k in KEYS) for r in records]
        == list(design(stage, choice and choice["mass"])),
        "unexpected trial set",
    )
    sessions, inventories = [], []
    by_group = defaultdict(list)
    only_cases = defaultdict(list)
    for r in records:
        rows, budgets = rows_for_record(r, stage)
        sessions.extend(rows)
        inventories.extend(budgets)
        for x in rows:
            key = tuple(x[k] for k in ("name", "shape", "arm", "stage", "mode"))
            by_group[x["mass"], *key].append(x)
            only_cases[key].append(x)
    groups = []
    for (mass, name, shape_name, arm, where, mode), points in sorted(by_group.items()):
        group = {
            "mass": mass,
            "name": name,
            "shape": shape_name,
            "arm": arm,
            "stage": where,
            "mode": mode,
        }
        tags = ("probes", "assigned", "clear", "active")
        group.update({k: sum(p[k] for p in points) for k in tags})
        group["sessions"] = len(points)
        for k in ("reference_codes", "probe_codes", "recruitment", "mean_spikes"):
            group[k] = mean(x[k] for x in points)
        groups.append(group)
    result = {"groups": groups, "sessions": sessions, "inventory": inventories}
    if stage == "confirm":
        result["effects"] = effects(only_cases)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("pilot", "confirm"))
    parser.add_argument("--ingest", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    directory = RESULTS / args.stage
    archive = directory / "observations.json.gz"
    choice_path = RESULTS / "selection.json"
    if args.ingest:
        data = extract(args.stage, args.ingest)
        tables = summary(data)
        directory.mkdir(parents=True, exist_ok=False)
        runner.save(archive, data)
        for k, rows in tables.items():
            write(directory / (k + ".csv"), rows)
        if args.stage == "pilot":
            check(not choice_path.exists(), "selection already fixed")
            runner.save(choice_path, choose(tables["groups"]))
    data = runner.load(archive)
    tables = summary(data)
    choice = runner.load(choice_path)
    if args.stage == "pilot":
        check(choice == choose(tables["groups"]), "pilot selection mismatch")
        print("Selection locked", choice)
    else:
        check(
            choice == data["manifest"]["selection"], "confirmation selection mismatch"
        )
        print("Confirmed records", len(data["records"]))
    with TemporaryDirectory() as tmp:
        for k, rows in tables.items():
            testpath = Path(tmp) / (k + ".csv")
            write(testpath, rows)
            check(
                testpath.read_bytes() == (directory / testpath.name).read_bytes(),
                "changed table",
            )
    if args.replay:
        replay = extract(args.stage, args.replay)
        summary(replay)
        identity = lambda data: [(r["inputs"], r["sha"]) for r in data["records"]]
        check(identity(replay) == identity(data), "native replay changed")
        print(len(data["records"]), "exact native replays")


if __name__ == "__main__":
    main()
