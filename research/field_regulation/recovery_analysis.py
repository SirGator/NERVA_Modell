"""Recompute field decay and contrast frozen-weight trajectories."""

import argparse
import math
import shutil
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

import numpy as np

from fixed_vision.analysis import LAYERS, activity, require
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed
from selectivity.tables import write

from .analysis import audit
from .effects import estimate
from .recovery import MODES, STEPS, design, request


def parse(s, item):
    job, tags = request(s)
    result = item["result"]
    require(
        item["spec"] == s
        and item["tags"] == tags
        and not item["cost"].get("reason")
        and lab.digest(job) == item["request_sha"]
        and lab.digest(result) == item["output_sha"],
        "record",
    )
    audit(s, result)
    snapshots = np.array(result["thresholds"])
    base = np.array([p[1] for p in result["parameters"]])
    require(snapshots.shape == (184, 256), "samples")
    clock = 0
    blank = quiet = 0
    doses = Counter()
    observations = []
    for f, tag, e in zip(job["frames"], tags, result["rows"], strict=True):
        stats = e["stats"]
        require(
            clock == e["at"]
            and not stats["weight_changes"]
            and not stats["moved"]
            and len(e["spikes"]) == stats["spikes"],
            "time, shape, weights",
        )
        if tag is None:
            clock += 32000
            if f["input"] is None:
                quiet += len(e["spikes"])
            else:
                doses[f["input"]] += 1
            continue
        n, v, k = tag
        require(clock == (0 if n == -1 else (n + 24) * 32000), "phase")
        spike_activity = activity(e)
        if v == "empty":
            blank += len(e["spikes"])
        level = snapshots[clock // 32000 - 1] if clock else base
        r = {
            "id": s["id"],
            "pause_ms": n * 32 if n != -1 else -1,
            "view": v,
            "side": k,
            "encountered_last": int(k != s["lead"]) if v != "empty" else None,
            "spikes": stats["spikes"],
            "arrivals": stats["arrivals"],
        }
        for j, (layer, a) in enumerate(zip(LAYERS, spike_activity, strict=True)):
            r[layer] = format(a["code"], "x")
            r[layer + "_active"] = a["active"]
            r[layer + "_threshold"] = float(np.mean(level[j * 64 : j * 64 + 64]))
        observations.append(r)
    require(
        clock == result["sim_us"] == 184 * 32000 and doses == {k: 6 for k in range(4)}, "exposures"
    )
    delta = snapshots[23] - base
    error = (
        float(np.max(np.abs(snapshots[-1] - base - delta * math.exp(-4)))) if not quiet else None
    )
    if not quiet:
        require(error < 1e-4, "decay mismatch")
    run = dict(
        **{k: v for k, v in s.items() if k != "field"},
        request=item["request_sha"],
        output=item["output_sha"],
        graph=lab.digest(result["initial"]),
        currents=lab.digest(result["currents"]),
        thresholds=lab.digest(snapshots.tolist()),
        sim_us=clock,
        blank_spikes=blank,
        quiet_spikes=quiet,
        decay_error=error,
        mean_initial_shift=float(delta[:64].mean()),
        mean_remaining_shift=float((snapshots[-1] - base)[:64].mean()),
    )
    return run, observations


def analyze(root, output):
    jobs = list(design())
    require(
        jobs == lab.load(root / "manifest.json.gz")["jobs"]
        and not lab.load(root / "failures.json"),
        "jobs",
    )
    grouped = defaultdict(list)
    runs, probes, resources = [], [], []
    starts = {}
    for s in jobs:
        item = lab.load(root / (s["id"] + ".json.gz"))
        run, records = parse(s, item)
        key = s["seed"], s["family"]
        compare = run["graph"], run["currents"]
        require(starts.setdefault(key, compare) == compare, "unpaired")
        grouped[s["series"], s["model"], *key].append((run, records))
        runs.append(run)
        probes.extend(records)
        resources.append(dict(id=s["id"], **item["cost"]))
    by_model = defaultdict(list)
    for (series, model, seed, family), bundle in grouped.items():
        require(len(bundle) == 2 and {r["lead"] for r, _ in bundle} == {0, 1}, "paired orders")
        valid = not any(r["blank_spikes"] for r, _ in bundle)
        store = {
            (r["lead"], p["side"], p["pause_ms"], p["view"]): p
            for r, records in bundle
            for p in records
            if p["view"] != "empty"
        }
        row = {
            "seed": seed,
            "family": family,
            "series": series,
            "model": model,
            "valid": int(valid),
        }

        def good(k, store=store):
            return all(
                0 < store[lead, k, n * 32, v][l + "_active"] < 58
                for lead, n, v, l in product(range(2), STEPS, ("shift", "two"), "SC")
            )

        row["stable"] = sum(valid and good(k) for k in range(2))
        for t in (-1, 0, 384, 2560, 5120):
            for v, l in product(("shift", "two"), "SC"):
                vals = [
                    store[lead, k, t, v][l + "_active"] for lead, k in product(range(2), range(2))
                ]
                label = f"{t}_{l}_{v}_"
                row[label + "silent"] = vals.count(0)
                row[label + "saturated"] = sum(x >= 58 for x in vals)
                row[label + "active"] = sum(vals)
                row[label + "first_minus_last"] = vals[0] + vals[3] - vals[1] - vals[2]
        by_model[series, model].append(row)
    summary, effects, gates = [], [], {}
    for series in ("one", "two"):

        def grid(model, key, denominator=4, series=series):
            return crossed(by_model[series, model], lambda datum: datum[key] / denominator)

        def effect(model, metric, x, series=series):
            est = estimate(x)
            effects.append(dict(series=series, model=model, metric=metric, **est))
            return est

        active = {}
        for model in MODES:
            block = by_model[series, model]
            require(len(block) == 12, "block")
            for t in (-1, 0, 384, 2560, 5120):
                result = {
                    "series": series,
                    "model": model,
                    "pause_ms": t,
                    "motifs": 24,
                    "sequences": 48,
                    "stable": sum(x["stable"] for x in block),
                }
                result.update(
                    {
                        k.split("_", 1)[1]: sum(x[k] for x in block)
                        for k in block[0]
                        if k.startswith(f"{t}_")
                    }
                )
                summary.append(result)
            metrics = {}
            for measure, sign in (
                ("S_shift_active", 1),
                ("C_shift_silent", -1),
                ("S_two_saturated", 1),
            ):
                diff = sign * (grid(model, "5120_" + measure) - grid(model, "384_" + measure))
                effect(model, measure + "_recovery", diff)
                metrics[measure] = diff
            active[model] = metrics
        tests = {}
        for k, x in active["field"].items():
            est = effect("field", k + "_minus_lower", x - active["lower"][k])
            tests[k] = bool(est["mean"] >= (4 if k == "S_shift_active" else 0.20) and est["lo"] > 0)
        tests["blank"] = all(r["valid"] for m in ("field", "lower") for r in by_model[series, m])
        tests["recovery"] = all(tests.values())
        fixed = grid("static", "stable", 2)
        contrast = effect("static", "joint_minus_nested", fixed - grid("nested", "stable", 2))
        tests["joint"] = bool(
            fixed.mean() >= 0.25 and contrast["mean"] >= 0.15 and contrast["lo"] > 0
        )
        for k in ("C_shift_silent", "S_two_saturated"):
            delta = sum(
                grid("nested", str(t * 32) + "_" + k) - grid("static", str(t * 32) + "_" + k)
                for t in STEPS
            ) / len(STEPS)
            est = effect("static", k + "_reduction", delta)
            tests["static_" + k] = bool(est["mean"] >= 0.1)
        tests["static"] = (
            tests["joint"] and tests["static_C_shift_silent"] and tests["static_S_two_saturated"]
        )
        gates[series] = tests
    output.mkdir(parents=True, exist_ok=True)
    for name, data in (
        ("runs.csv.gz", runs),
        ("probes.csv.gz", probes),
        ("resources.csv.gz", resources),
        ("bundle.csv.gz", [r for block in by_model.values() for r in block]),
        ("summary.csv", summary),
        ("effects.csv", effects),
    ):
        write(output / name, data)
    lab.save(output / "gates.json", gates)
    shutil.copyfile(root / "manifest.json.gz", output / "manifest.json.gz")
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    analyze(args.folder, args.output)
