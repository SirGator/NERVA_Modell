"""Audit the native budgets and run the paired, threshold-independent comparisons."""

import argparse
import itertools
from collections import defaultdict
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import numpy as np

from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from relay_transfer.analysis import (
    BANK,
    CELLS,
    CONTACTS,
    WINDOW,
    cosine,
    expected_input,
    first_difference,
    histogram,
    trial_valid,
)
from selectivity.tables import write
from temporal_access.study import checksum

from .study import HERE, LAB, REFERENCE, config, design, params, settings

EPSILON = 1e-6
THRESHOLD = 0.85
PRESERVATION = 0.05
MIN_MARGIN = 0.01
TREATMENTS = ("offset", "strength", "delay_us")
RESULTS = HERE / "results"


def validate(archive, stage, assignment, variants):
    check(
        archive["stage"] == stage
        and tuple(archive["assignment"]) == assignment
        and archive["cost"]["exit"] == 0
        and runner.digest(archive["result"]) == archive["sha"],
        "invalid archive",
    )
    native = archive["result"]
    check(native["window_us"] == WINDOW, "observation window")
    check(
        [params(v["setting"]) for v in native["variants"]] == list(variants),
        "native assignment",
    )
    strong, weak = native["strong_pulses"], native["weak_pulses"]
    check(len(strong) == len(weak) == len(archive["images"]), "pulse files")
    check(len(strong) == (8 if assignment[0] == "raster" else 12), "scene count")
    for large, small in zip(strong, weak, strict=True):
        check(
            [p for p in large if p[0] in (250, 3850)] == small,
            "weak train is not a subset",
        )
        check(
            {p[1] for p in large} == {p[1] for p in small},
            "weak train changed addresses",
        )
    budgets = [v["inventory"] for v in native["variants"]]
    expected = [CELLS, BANK // 4, CONTACTS, CONTACTS, 2 * BANK]
    masses = defaultdict(list)
    for variant, inventory in zip(variants, budgets, strict=True):
        check(
            [
                inventory[k]
                for k in (
                    "cells",
                    "inhibitory_cells",
                    "synapses",
                    "active_synapses",
                    "inhibitory_synapses",
                )
            ]
            == expected,
            "budget drift",
        )
        for key in ("degree_hash", "drive_hash"):
            check(
                inventory[key] == budgets[0][key],
                "cell degrees or excitatory routes differ",
            )
        masses[variant[1]].append(inventory["effective_inhibition"])
    for values in masses.values():
        check(
            max(values) - min(values) < 1e-5,
            "paired inhibitory input differed after compensation",
        )
    arrivals = {}
    for v in native["variants"]:
        check(
            [(c["crowded"], c["weak"]) for c in v["conditions"]]
            == list(itertools.product((False, True), repeat=2)),
            "missing condition",
        )
        for c in v["conditions"]:
            background = native["background"] if c["crowded"] else []
            trials = [c["blank"], *c["trials"]]
            expected = [
                expected_input(background, p)
                for p in [[], *(weak if c["weak"] else strong)]
            ]
            for i, (trial, inp) in enumerate(zip(trials, expected, strict=True)):
                trial_valid(trial, inp, None)
                before = (trial["arrivals"][:3], trial["magnitude"][:3])
                ident = (c["crowded"], c["weak"], i)
                check(
                    arrivals.setdefault(ident, before) == before,
                    "emitted sensory input differs",
                )
    return native


def decision(scores, expected):
    # A missing rival invalidates the entire reference bank. This prevents
    # silence from being rewarded as perceptual separation.
    if any(v is None for v in scores):
        return {
            "correct": 0,
            "cut": 0,
            "margin": -2.0,
            "own": 0.0,
            "rival": 1.0,
            "usable": 0,
        }
    own = scores[expected]
    rival = max(v for i, v in enumerate(scores) if i != expected)
    return {
        "correct": int(own - rival > EPSILON),
        "cut": int(own >= THRESHOLD > rival),
        "margin": own - rival,
        "own": own,
        "rival": rival,
        "usable": 1,
    }


def measurements(condition, bank):
    all_trials = condition["trials"]
    n = len(all_trials) // 2
    raw = histogram(condition["blank"]["spikes"][bank])
    vectors = [histogram(trial["spikes"][bank]) for trial in all_trials[:n]]
    for scene, trial in enumerate(all_trials[n:]):
        spikes = trial["spikes"][bank]
        v = histogram(spikes)
        simple = [cosine(v, x) for x in vectors]
        delta = [cosine(v - raw, x - raw) for x in vectors]
        yield {
            "scene": scene,
            "scores": simple,
            "delta_scores": delta,
            "signal": int(np.any(v != raw)),
            "silence": int(not spikes),
            "spikes": len(spikes),
            "recruited": len({i for _, i in spikes}),
            "difference_us": first_difference(
                spikes, condition["blank"]["spikes"][bank]
            ),
            "inhibitory_events": sum(trial["arrivals"][7:]),
            "inhibitory_magnitude": sum(trial["magnitude"][7:]),
        }


def extract(stage, origin):
    manifest = runner.load(origin / "manifest.json.gz")
    check(manifest["stage"] == stage, "manifest stage")
    variants = settings(stage, manifest["decision"])
    check(
        list(variants) == [tuple(p) for p in manifest["settings"]],
        "planned configurations",
    )
    evidence = []
    for kind, family, seed in design(stage):
        arc = runner.load(origin / f"{kind}-{family}-{seed}.json.gz")
        data = validate(arc, stage, (kind, family, seed), variants)
        item = {
            "kind": kind,
            "family": family,
            "seed": seed,
            "cost": arc["cost"],
            "sha": arc["sha"],
            "images": arc["images"],
        }
        item["condition_inputs"] = []
        item["arms"] = []
        for i, v in enumerate(data["variants"]):
            trial = {
                "settings": v["setting"],
                "inventory": v["inventory"],
                "witness": v["witness"],
                "probes": [],
            }
            for c in v["conditions"]:
                flags = {"crowded": c["crowded"], "weak": c["weak"]}
                if i == 0:
                    item["condition_inputs"].append(
                        {**flags, "rows": list(measurements(c, 0))}
                    )
                trial["probes"].append({**flags, "rows": list(measurements(c, 2))})
            item["arms"].append(trial)
        evidence.append(item)
    return {"manifest": manifest, "records": evidence}


def session_summary(data):
    sessions = []
    witnesses = []
    budgets = []
    for item in data["records"]:
        key = {k: item[k] for k in ("kind", "family", "seed")}
        for source, target in [
            (item["condition_inputs"], None),
            *((a["probes"], a) for a in item["arms"]),
        ]:
            if target:
                opt = target["settings"]
                budgets.append({**key, **opt, **target["inventory"]})
                for d in target["witness"] or []:
                    for bank, alone, stimulated in zip(
                        ("relay", "receiver"), d["alone"], d["parallel"], strict=True
                    ):
                        witnesses.append(
                            {
                                **key,
                                **opt,
                                "competitor_offset": d["offset"],
                                "aligned": d["aligned"],
                                "bank": bank,
                                "alone": len(alone),
                                "competing": len(stimulated),
                                "first_us": min(stimulated, default=None),
                            }
                        )
            else:
                opt = config((-1, 0, 0))
            for condition in source:
                examples = []
                for sample in condition["rows"]:
                    n = sample["scene"]
                    d = decision(sample["scores"], n)
                    d["difference_correct"] = decision(sample["delta_scores"], n)[
                        "correct"
                    ]
                    examples.append({**sample, **d})
                denom = len(examples)
                check(denom == (4 if item["kind"] == "raster" else 6), "sample count")
                fields = (
                    "correct",
                    "cut",
                    "margin",
                    "own",
                    "rival",
                    "usable",
                    "difference_correct",
                    "spikes",
                    "signal",
                    "silence",
                    "recruited",
                    "inhibitory_events",
                    "inhibitory_magnitude",
                )
                delays = [
                    x["difference_us"]
                    for x in examples
                    if x["difference_us"] is not None
                ]
                r = {
                    **key,
                    **opt,
                    "crowded": condition["crowded"],
                    "weak": condition["weak"],
                    "trials": denom,
                    **{k: sum(s[k] for s in examples) / denom for k in fields},
                    "difference_us": median(delays) if delays else None,
                }
                sessions.append(r)
    return sessions, budgets, witnesses


def tables(data):
    manifest = data["manifest"]
    stage = manifest["stage"]
    check(
        [(r["kind"], r["family"], r["seed"]) for r in data["records"]]
        == list(design(stage)),
        "incomplete campaign",
    )
    for path, sha in manifest["source"].items():
        check(checksum(LAB.parents[1] / path) == sha, "changed source: " + path)
    sessions, budgets, witnesses = session_summary(data)
    groups = defaultdict(list)
    keys = ("kind", *TREATMENTS, "crowded", "weak")
    for row in sessions:
        groups[tuple(row[k] for k in keys)].append(row)
    summaries = []
    for key, rows in sorted(groups.items()):
        stats = {
            k: sum(r[k] for r in rows) / len(rows)
            for k in (
                "correct",
                "cut",
                "margin",
                "own",
                "rival",
                "usable",
                "difference_correct",
                "spikes",
                "signal",
                "silence",
                "recruited",
                "inhibitory_events",
                "inhibitory_magnitude",
            )
        }
        delays = [r["difference_us"] for r in rows if r["difference_us"] is not None]
        summaries.append(
            {
                **dict(zip(keys, key, strict=True)),
                "n": len(rows),
                "trials": sum(r["trials"] for r in rows),
                **stats,
                "difference_us": median(delays) if delays else None,
            }
        )
    metrics = (
        "margin",
        "correct",
        "cut",
        "signal",
        "silence",
        "own",
        "rival",
        "difference_correct",
    )
    usable = settings(stage, manifest["decision"])
    contrasts = []
    gates = []
    for kind, setting in itertools.product(
        sorted({s["kind"] for s in sessions}), usable
    ):
        if not setting[0]:
            continue
        matched = (0, *setting[1:])
        controls = tuple(dict.fromkeys((matched, REFERENCE)))
        stats = {}
        for control, crowded, weak in itertools.product(
            controls, (False, True), (False, True)
        ):
            a, b = (groups[kind, *s, crowded, weak] for s in (setting, control))
            for metric in metrics:
                pa, pb = (crossed(x, lambda r, m=metric: r[m]) for x in (a, b))
                h = interval(pa - pb)
                contrasts.append(
                    {
                        "kind": kind,
                        **config(setting),
                        "control_strength": control[1],
                        "control_delay_us": control[2],
                        "crowded": crowded,
                        "weak": weak,
                        "metric": metric,
                        **h,
                    }
                )
                stats[control, crowded, weak, metric] = h

        def preserve(control, crowded, weak, metric, lower, estimates=stats):
            estimate = estimates[control, crowded, weak, metric]
            point = estimate["mean"]
            value = point if stage == "screen" else estimate["low" if lower else "high"]
            return value >= -PRESERVATION if lower else value <= PRESERVATION

        preserved = all(
            all(
                preserve(c, crowded, True, m, m != "silence")
                for m in ("correct", "signal", "silence")
            )
            for c, crowded in itertools.product(controls, (False, True))
        )
        strong = all(preserve(c, True, False, "correct", True) for c in controls)
        gain = stats[matched, True, True, "margin"]
        source = next(
            r["correct"]
            for r in summaries
            if (r["kind"], r["offset"], r["crowded"], r["weak"])
            == (kind, -1, True, True)
        )
        gates.append(
            {
                "kind": kind,
                **config(setting),
                "input": source,
                "gain": gain["mean"],
                "low": gain["low"],
                "high": gain["high"],
                "weak_preserved": preserved,
                "strong_preserved": strong,
                "passed": gain["mean"] >= MIN_MARGIN
                and (stage == "screen" or gain["low"] > 0)
                and source >= 0.90
                and preserved
                and strong,
            }
        )
    return {
        "groups": summaries,
        "sessions": sessions,
        "budgets": budgets,
        "witness": witnesses,
        "effects": contrasts,
        "gates": gates,
    }


def select(gates):
    eligible = [
        r
        for r in gates
        if r["kind"] == "raster" and r["weak_preserved"] and r["strong_preserved"]
    ]
    candidates = eligible or [r for r in gates if r["kind"] == "raster"]
    first = min(candidates, key=lambda r: (-round(r["gain"], 12), *params(r)))
    return {
        "candidate": params(first),
        "preservation_in_screen": bool(eligible),
        "pass_in_screen": first["passed"],
        "screen_margin": first["gain"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("screen", "confirm"))
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    directory = RESULTS / args.stage
    observations = directory / "observations.json.gz"
    selection = RESULTS / "selection.json"
    if args.raw:
        data = extract(args.stage, args.raw)
        directory.mkdir(parents=True, exist_ok=False)
        outcome = tables(data)
        runner.save(observations, data)
        for label, rows in outcome.items():
            write(directory / (label + ".csv"), rows)
        if args.stage == "screen":
            check(not selection.exists(), "selection already frozen")
            runner.save(selection, select(outcome["gates"]))
    data = runner.load(observations)
    outcome = tables(data)
    with TemporaryDirectory() as tmp:
        for label, rows in outcome.items():
            out = Path(tmp) / (label + ".csv")
            write(out, rows)
            check(
                out.read_bytes() == (directory / out.name).read_bytes(),
                "changed report",
            )
    choice = runner.load(selection)
    if args.stage == "screen":
        check(
            runner.encode(choice) == runner.encode(select(outcome["gates"])),
            "changed selection",
        )
        print("Selection locked", choice)
    else:
        check(choice == data["manifest"]["decision"], "selection leakage")
        print("Confirmed gates", outcome["gates"])
    if args.replay:
        second = extract(args.stage, args.replay)
        first = [
            {k: v for k, v in item.items() if k != "cost"} for item in data["records"]
        ]
        later = [
            {k: v for k, v in item.items() if k != "cost"} for item in second["records"]
        ]
        check(first == later, "native histories changed")
        print(len(first), "exact native replays")


if __name__ == "__main__":
    main()
