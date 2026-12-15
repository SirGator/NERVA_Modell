"""Crossed intervals, locked forecasts and admissibility. No calls into the simulator."""

from collections import defaultdict
from math import ceil
from statistics import mean

from .fit_models import crossed, interval
from .metrics import csv_write, read
from .replay import SERIES
from .runner import digest, load, save


def group_by(rows):
    result = defaultdict(list)
    for r in rows:
        result[r["group"]].append(r)
    return result


def numeric(r, key):
    return float(r[key]) if key == "dimension" and r[key] else int(r[key] or 0)


def summary(stage, group, values, latency):
    r = values[0]

    def total(k):
        return sum(numeric(v, k) for v in values)

    def maximum(k):
        return max(numeric(v, k) for v in values)

    q = total("queries")
    n = len(values)
    if len(latency) != q:
        raise ValueError(f"{stage} {group} incomplete latency")
    t90 = sorted(latency)[ceil(0.9 * q) - 1]
    measured = {
        k: total(k)
        for k in (
            "queries",
            "bin4",
            "bin1",
            "bin2",
            "bin8",
            "count",
            "first",
            "silent",
            "saturated",
            "active",
            "A",
            "ties",
            "different_input",
            "different_current",
            "different_eye",
            "different_codes",
            "collisions",
            "output_spikes",
            "known",
            "novel",
            "moved",
            "perturbed",
            "background",
            "baseline",
            "pre_n",
            "early_A",
            "after_rest",
            "retained",
            "new_B",
            "final_B",
            "cut",
            "source_spikes",
            "delay_us",
            "inhibitory",
            "pairs",
            "switches",
            "grown",
        )
    }
    acc, lower, upper = interval(crossed(values, lambda r: int(r["bin4"]) / int(r["queries"])))
    benefit, tlo, thi = interval(
        crossed(values, lambda r: (int(r["bin4"]) - int(r["bin1"])) / int(r["queries"]))
    )
    retention = total("retained") / total("early_A") if total("early_A") else None
    enough = (
        acc >= 0.5
        and total("silent") <= 0.1 * q
        and total("saturated") <= 0.1 * q
        and t90 <= 10000
        and retention is not None
        and retention >= 0.75
        and min(total("early_A"), total("final_B")) >= n
        and maximum("actual") <= 4096
        and maximum("final_s") <= 98304
        and maximum("wall_us") <= 90000000
        and maximum("peak_kib") <= 2097152
    )
    dims = [numeric(v, "dimension") for v in values if v["dimension"]]
    return dict(
        stage=stage,
        group=group,
        nets=len({v["seed"] for v in values}),
        sources=len({v["family"] for v in values}),
        runs=n,
        **{
            k: r[k]
            for k in ("p", "P", "scaled", "n", "degree", "port", "layout", "arm", "drive", "s", "cells")
        },
        **measured,
        accuracy=acc,
        lo=lower,
        hi=upper,
        benefit=benefit,
        tlo=tlo,
        thi=thi,
        silent_rate=total("silent") / q,
        saturated_rate=total("saturated") / q,
        occupancy=total("active") / (int(r["cells"]) * q),
        p90_us=t90,
        retention=retention,
        dimension=mean(dims) if dims else None,
        defined_dimension=len(dims),
        min_hamming=min(int(v["min_hamming"]) for v in values),
        mean_hamming=mean(float(v["mean_hamming"]) for v in values),
        actual_max=maximum("actual"),
        synapses_max=maximum("final_s"),
        weight_removed=sum(float(v["weight"]) for v in values),
        cpu_us=total("cpu_us"),
        wall_us=total("wall_us"),
        peak_kib=maximum("peak_kib"),
        wall_max_us=maximum("wall_us"),
        sim_us=total("sim_us"),
        eligible=int(enough),
    )


def effect(data, stage, g, ref_stage, ref):
    a, b = data[stage][g], data[ref_stage][ref]
    if {(r["seed"], r["family"], r["stimulus_sha"]) for r in a} != {
        (r["seed"], r["family"], r["stimulus_sha"]) for r in b
    }:
        raise ValueError(f"unpaired {g} {ref}")

    def measure(r):
        q = int(r["queries"])
        return [int(r[k]) / q for k in ("bin4", "silent", "saturated")] + [
            int(r["active"]) / q / int(r["cells"])
        ]

    delta = crossed(a, measure) - crossed(b, measure)
    point, lo, hi = interval(delta[:, :, 0])
    _, sil, sat, act = delta.mean((0, 1))
    return {
        "stage": stage,
        "group": g,
        "ref_stage": ref_stage,
        "reference": ref,
        "nets": delta.shape[0],
        "sources": delta.shape[1],
        "paired": point,
        "lo": lo,
        "hi": hi,
        "silence": sil,
        "saturation": sat,
        "occupancy": act,
        "activity_match": int(max(abs(sil), abs(sat), abs(act)) <= 0.05),
    }


def effects(data):
    for stage in ("confirm", "replicate"):
        for g in ("time", "middle", "double", "large", "lag", "layout"):
            yield effect(data, stage, g, stage, "middle" if g in ("layout", "lag") else "small")
    for g in data["controls"]:
        prefix = g.rsplit("-", 1)[0]
        if not g.endswith("-full"):
            yield effect(data, "controls", g, "controls", prefix + "-full")
    for stage in ("regions", "debian"):
        for g in data[stage]:
            if g != "base":
                yield effect(data, stage, g, stage, "other" if g == "relay" else "base")
    for g in ("fixed", "random"):
        yield effect(data, "regions", "active", "regions", g)
    yield effect(data, "debian", "down", "debian", "matched")
    for g in data["width"]:
        yield effect(data, "width", g, "debian", "legacy")
    for g in data["diagnosis"]:
        if g.endswith("-full"):
            yield effect(data, "diagnosis", g, "diagnosis", g[:-4] + "frozen")
    for g in data["contrasts"]:
        n = g.split("-")[-1]
        yield effect(data, "contrasts", g, "matrix", f"p2n{n}d16")
        if g.startswith("wide"):
            yield effect(data, "contrasts", g, "contrasts", f"fixed-{n}")


def forecast(rows, lock):
    model = lock["models"]["bin4"]
    for row in rows:
        group = row["group"]
        if row["stage"] not in ("confirm", "replicate"):
            continue
        estimate = model["predictions"][group]
        residual = row["accuracy"] - estimate
        primary = group in ("middle", "large")
        yield {
            "series": row["stage"],
            "group": group,
            "primary": int(primary),
            "p": row["p"],
            "n": row["n"],
            "d": row["degree"],
            "predicted": estimate,
            "observed": row["accuracy"],
            "lo": row["lo"],
            "hi": row["hi"],
            "residual": residual,
            "absolute_error": abs(residual),
            "passed": int(abs(residual) <= 0.10) if primary else None,
        }


def analyze(root, dest):
    rows, groups = [], {}
    for stage in SERIES[2:]:
        data = group_by(read(root / stage / "scores.csv"))
        groups[stage] = data
        times = defaultdict(list)
        for t in read(root / stage / "trials.csv.gz"):
            if t["stage"] == "post" and int(t["view"]) in (2, 3, 4):
                first = int(t["latency_us"])
                times[t["group"]].append(first if first >= 0 else 12001)
        for g, v in data.items():
            rows.append(summary(stage, g, v, times[g]))
    csv_write(dest / "summary.csv", rows)
    csv_write(dest / "effects.csv", effects(groups))
    lock = load(root / "forecasts.json")
    for label in ("confirm", "replicate"):
        if load(root / label / "locked.json")["sha256"] != digest(lock):
            raise ValueError("unlocked forecast")
    predictions = list(forecast(rows, lock))
    csv_write(dest / "predictions.csv", predictions)
    primary = [r for r in predictions if r["primary"]]
    model = lock["models"]["bin4"]
    times = [r for r in rows if r["group"] == "time" and r["stage"] in ("confirm", "replicate")]
    ok = all(r["passed"] for r in primary)
    time_pass = len(times) == 2 and all(r["benefit"] >= 0.15 and r["tlo"] > 0 for r in times)

    # Diagnostic non-dominance of accuracy, cells, contacts and response latency.
    # This frontier does not replace checking joint admissibility.
    def dominates(a, b):
        x = [-a["accuracy"], a["actual_max"], a["synapses_max"], a["p90_us"]]
        y = [-b["accuracy"], b["actual_max"], b["synapses_max"], b["p90_us"]]
        return all(i <= j for i, j in zip(x, y)) and x != y

    matrix = [r for r in rows if r["stage"] == "matrix"]
    front = [r["group"] for r in matrix if not any(dominates(t, r) for t in matrix if t["p"] == r["p"])]
    report = {
        "models": lock["models"],
        "calibration": lock["calibration"],
        "eligible": [(r["stage"], r["group"]) for r in rows if r["eligible"]],
        "pareto_by_raster": front,
        "forecast_digest": digest(lock),
        "dependencies": [
            {
                "dependency_id": "E06-E12",
                "target_variable": "strict bin4 proportion",
                "predictors": model["terms"],
                "model_family": "logit ridge, equal weight per grid point",
                "coefficients_and_intervals": [model["coefficients"], model["coef_ci"]],
                "units": "log2 ratios of side length, neurons, incoming edges/cell",
                "reference_configuration": [2, 512, 16],
                "observed_domain": "p=1/2/4 N=256/512/1024/2048 d=8/16/24",
                "excluded_domain": "other stimuli, delays, layouts, extrapolation",
                "interactions": model["terms"][7:],
                "seed_and_stimulus_protocol": "101..106 x 21,22; 201..216 x 31..34; 301..316 x 41..44",
                "calibration_and_holdout_ids": ["matrix", "confirm", "replicate"],
                "fit_and_prediction_error": {
                    "rmse": model["rmse"],
                    "primary_mae": mean(r["absolute_error"] for r in primary),
                    "max_error": max(r["absolute_error"] for r in primary),
                },
                "residual_diagnostics": model["residual_by_logN"],
                "potential_confounders": [
                    "active addresses coupled to p",
                    "saturation",
                    "two training sources",
                ],
                "matched_control_results": "effects.csv",
                "lean_theorem_refs": ["ScalingLaws.unfixed_tail", "Feasibility.minimum_iff"],
                "assumptions_not_verified_in_rust": "no universal functional family, no monotonicity",
                "status": "validated_in_domain" if ok else "rejected",
            },
            {
                "dependency_id": "E04",
                "target_variable": "paired strict accuracy difference",
                "predictors": ["4 bins versus 1"],
                "model_family": "paired empirical contrast",
                "coefficients_and_intervals": [[t[k] for k in ("benefit", "tlo", "thi")] for t in times],
                "units": "absolute difference",
                "reference_configuration": [2, 512, 24],
                "observed_domain": "12 ms, same trajectories, six alternatives",
                "excluded_domain": "other d, VM and internally exploited time",
                "interactions": ["activity", "d", "N"],
                "seed_and_stimulus_protocol": "201..216 x 31..34; 301..316 x 41..44",
                "calibration_and_holdout_ids": ["matrix", "confirm", "replicate"],
                "fit_and_prediction_error": "two independent lower 95% limits >0 and estimates >=0.15 required",
                "residual_diagnostics": "time rows in summary.csv",
                "potential_confounders": ["saturation", "layout"],
                "matched_control_results": "same spikes by design; time-frozen and time-full in diagnosis",
                "lean_theorem_refs": ["TemporalCapacity.raster_count", "TemporalCapacity.same_count"],
                "assumptions_not_verified_in_rust": "realizable patterns need not fill the alphabet",
                "status": "validated_in_domain" if time_pass else "rejected",
            },
        ],
    }
    save(dest / "fits.json", report)
    return report
