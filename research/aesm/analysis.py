"""Read-only trial accounting. Empty probes, identity intersections and paired comparisons."""

import argparse
import csv
import gzip
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path

import numpy as np

from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices, interval
from neural_scaling.metrics import csv_write

from .study import BANK, COHORTS, design, request, stationary

KEY = ("cohort", "n", "mixed", "arm", "budget")
COST = (
    "spikes",
    "arrivals",
    "weight_changes",
    "demand",
    "spent",
    "supplied",
    "shortage",
    "rejected",
    "delay_changes",
    "formed",
    "pruned",
    "moved",
    "born",
    "removed",
    "protected",
    "transferred",
    "uncovered_operation",
    "masked",
    "overflow",
    "discarded",
)


def mask(values):
    return hex(sum(1 << j for j in values))


def acquisition(hits):
    """The first and second order are relative to a session's first learning block."""

    def any_response(stage):
        return hits[stage, "clean", 0] | hits[stage, "clean", 1]

    def selective(stage, d, test="clean"):
        return hits[stage, test, d] - hits[stage, test, 1 - d]

    new_a = (selective("early", 0) & selective("rest", 0)) - any_response("pre")
    new_b = selective("post", 1) - any_response("pre") - any_response("early") - any_response("rest")
    sets = {}
    numbers = {}
    for i, (label, acquired) in enumerate((("a", new_a), ("b", new_b))):
        post = acquired & selective("post", i)
        quiet = post & selective("quiet", i)
        held = quiet & selective("interference", i)
        phases = {
            "new": acquired,
            "post": post,
            "quiet": quiet,
            "held": held,
            "robust": held & selective("interference", i, "omit"),
        }
        if ("interference", "zoom", i) in hits:
            phases["zoom"] = held & selective("interference", i, "zoom")
        for stage, ids in phases.items():
            sets[f"{stage}_{label}"] = mask(ids)
            numbers[f"{stage}_{label}"] = len(ids)
        numbers.setdefault(f"zoom_{label}", None)
        sets.setdefault(f"zoom_{label}", None)
    for k in ("new", "held", "robust", "zoom"):
        numbers[k + "_joint"] = (
            int(bool(numbers[k + "_a"] and numbers[k + "_b"])) if numbers[k + "_a"] is not None else None
        )
    numbers["paired_cells"] = min(numbers["robust_a"], numbers["robust_b"])
    numbers["pre_selective"] = len(selective("pre", 0) | selective("pre", 1))
    return numbers, sets


def graph_metrics(graph):
    edges = graph["contacts"]
    return {
        "n": len(graph["sites"]),
        "s": len(edges),
        "long": sum(e[5] >= 1.4 for e in edges),
        "length": sum(e[5] for e in edges),
        "delay_us": sum(e[4] for e in edges),
        "mass": sum(e[3] for e in edges),
        "sha": lab.digest(graph),
    }


def topology(res, s):
    before, after = res["initial"], res["end"]
    count = graph_metrics(before)
    final = graph_metrics(after)
    if count["n"] != s["n"] or count["s"] != s["n"] * 8:
        raise ValueError("unmatched anatomy")
    if s["arm"] == "frozen" and before != after:
        raise ValueError("frozen weights or anatomy changed")
    if not s["growth"] and not s["mobile"] and before["sites"] != after["sites"]:
        raise ValueError("unexpected growth or migration")
    starts = {tuple(e[:3]) for e in before["contacts"] if e[5] >= 1.4}
    retained = [e for e in after["contacts"] if tuple(e[:3]) in starts]
    if s["mixed"] and len(starts) < 2 * s["n"]:
        raise ValueError("missing long contacts")
    return {
        **{"initial_" + k: v for k, v in count.items()},
        **{"end_" + k: v for k, v in final.items()},
        "long_kept": len(retained),
        "long_still_far": sum(e[5] >= 1.4 for e in retained),
    }


def summarize(record, bank):
    s = record["spec"]
    res = record["result"]
    payload, tags = request(s, bank)
    if (
        lab.digest(payload) != record["request_sha"]
        or lab.digest(res) != record["output_sha"]
        or tags != list(map(tuple, record["tags"]))
        or payload["ports"] != record["ports"]
    ):
        raise ValueError("payload, response or schedule mismatch")
    channels = set(payload["ports"])
    output = s["n"] - len(channels)
    time = 0
    hits = {}
    events = []
    totals = Counter()
    for (stage, index, test), e in zip(tags, res["events"], strict=True):
        if time != e["at"]:
            raise ValueError("clock mismatch")
        stats = e["stats"]
        if stats["spent"] + stats["shortage"] != stats["demand"] or (
            s["refill"] is None and stats["shortage"]
        ):
            raise ValueError("budget identity")
        if (
            s["refill"] is not None
            and stats["before"] + stats["supplied"] != stats["after"] + stats["spent"] + stats["discarded"]
        ):
            raise ValueError("unbalanced inventory")
        if stats["spikes"] != len(e["spikes"]) or e["far_arrivals"] > stats["arrivals"]:
            raise ValueError("event counters")
        times = [t for t, j in e["spikes"] if j < s["n"] and j not in channels]
        active = {j for _, j in e["spikes"] if j < s["n"] and j not in channels}
        outside = sum(j >= s["n"] for _, j in e["spikes"])
        if test == "train":
            totals.update({k: stats[k] for k in COST})
            totals.update(descendant_spikes=outside, far_arrivals=e["far_arrivals"])
            time += 32000
        else:
            if any(
                stats[k]
                for k in ("weight_changes", "delay_changes", "formed", "pruned", "born", "moved", "removed")
            ):
                raise ValueError("probe changed tissue")
            hits[stage, test, index] = active
        events.append(
            {
                "id": s["id"],
                "stage": stage,
                "index": index,
                "test": test,
                "at": e["at"],
                "active": len(active),
                "cells": mask(active),
                "first_us": min(times) if times else None,
                "before_input": sum(t < 1000 for t in times),
                "silent": int(not active),
                "saturated": int(10 * len(active) >= 9 * output),
                "descendant_spikes": outside,
                "far_arrivals": e["far_arrivals"],
                **stats,
            }
        )
    if time != 1600000 or res["sim_us"] != time:
        raise ValueError("incomplete protocol")
    graph = topology(res, s)
    if not s["stdp"] and totals["weight_changes"]:
        raise ValueError("unexpected weight changes")
    if not s["delay"] and totals["delay_changes"]:
        raise ValueError("unexpected delay changes")
    if not s["wiring"] and (totals["formed"] or totals["pruned"]):
        raise ValueError("unexpected structural changes")
    if graph["end_n"] != s["n"] + totals["born"] - totals["removed"]:
        raise ValueError("cell count drift")
    memory, sets = acquisition(hits)
    readout = {}
    for stage in ("pre", "post", "quiet", "interference"):
        records = [r for r in events if r["stage"] == stage and r["test"] == "clean"]
        measured = [r["first_us"] for r in records if r["first_us"] is not None]
        readout.update(
            {f"{stage}_{k}": sum(r[k] for r in records) for k in ("active", "silent", "saturated")}
        )
        readout[stage + "_latency_sum"] = sum(measured)
        readout[stage + "_latency_n"] = len(measured)
    row = {
        **s,
        **graph,
        **totals,
        **readout,
        **memory,
        "sim_us": time,
        "stimulus_sha": lab.digest(res["currents"]),
        "request_sha": record["request_sha"],
        "output_sha": record["output_sha"],
        **record["cost"],
    }
    return row, events, {"id": s["id"], **sets}


def ratio_ci(x, y, scale=1.0):
    if not y.sum():
        return (None, None, None, 4000)
    i, j = indices(x.shape, 4000)
    a, b = [m[i[:, :, None], j[:, None, :]].sum(axis=(1, 2)) for m in (x, y)]
    ok = b > 0
    return (
        scale * float(x.sum() / y.sum()),
        *np.quantile(scale * a[ok] / b[ok], [0.025, 0.975]).tolist(),
        int((~ok).sum()),
    )


def contrasts(runs):
    groups = defaultdict(list)
    for r in runs:
        groups[tuple(r[k] for k in KEY)].append(r)
    estimates = []
    effects = []
    summaries = []
    maps = {}
    for key, rows in groups.items():
        name = dict(zip(KEY, key, strict=True))

        def rate(k, rows=rows):
            return crossed(rows, lambda item: item[k])

        totals = [
            *COST,
            "descendant_spikes",
            "far_arrivals",
            "new_a",
            "new_b",
            "held_a",
            "held_b",
            "quiet_a",
            "quiet_b",
            "robust_a",
            "robust_b",
            "initial_long",
            "long_kept",
            "long_still_far",
            "initial_s",
            "end_s",
            "end_n",
            "initial_length",
            "end_length",
            "initial_delay_us",
            "end_delay_us",
            "pre_selective",
            "new_joint",
            "held_joint",
            "robust_joint",
            "paired_cells",
            "cpu_us",
            "wall_us",
        ]

        summaries.append(
            {
                **name,
                "sessions": len(rows),
                **{k: sum(r[k] for r in rows) for k in totals},
                **{
                    k: sum(r[k] for r in rows) if key[0] == "debian" else None
                    for k in ("zoom_a", "zoom_b", "zoom_joint")
                },
                "peak_kib": max(r["peak_kib"] for r in rows),
            }
        )
        ratios = {
            "retention_a": ("held_a", "new_a", 1.0),
            "retention_b": ("held_b", "new_b", 1.0),
            "far_retention": ("long_kept", "initial_long", 1.0),
            "efficiency": ("paired_cells", "demand", 1e6),
            "covered_efficiency": ("paired_cells", "spent", 1e6),
            "shortage_fraction": ("shortage", "demand", 1.0),
            "initial_mean_lag_us": ("initial_delay_us", "initial_s", 1.0),
            "end_mean_lag_us": ("end_delay_us", "end_s", 1.0),
        }
        for stage in ("pre", "post", "quiet", "interference"):
            ratios[f"{stage}_first_us"] = (stage + "_latency_sum", stage + "_latency_n", 1.0)
        for metric, (num, den, scale) in ratios.items():
            x, y = rate(num), rate(den)
            v, lo, hi, miss = ratio_ci(x, y, scale)
            estimates.append(
                {
                    **name,
                    "metric": metric,
                    "num": x.sum(),
                    "den": y.sum(),
                    "scale": scale,
                    "value": v,
                    "lo95": lo,
                    "hi95": hi,
                    "undefined": miss,
                }
            )
        for metric in (
            "new_joint",
            "held_joint",
            "robust_joint",
            "pre_silent",
            "pre_saturated",
            "interference_silent",
            "interference_saturated",
        ):
            x = rate(metric)
            divisor = 1 if metric.endswith("joint") else 2
            v, lo, hi = interval(x / divisor)
            estimates.append(
                {
                    **name,
                    "metric": metric,
                    "num": x.sum(),
                    "den": len(rows) * divisor,
                    "scale": 1,
                    "value": v,
                    "lo95": lo,
                    "hi95": hi,
                    "undefined": 0,
                }
            )
        maps[key] = {
            k: rate(k)
            for k in ("robust_joint", "held_joint", "new_joint", "paired_cells", "demand", "spent")
        }
    for key, grid in maps.items():
        _, _, _, arm, budget = key
        if arm != "both":
            continue
        for other, control in maps.items():
            if key == other or key[:3] != other[:3] or (budget != other[4] and other[3] != "both"):
                continue
            for metric in ("new_joint", "held_joint", "robust_joint", "paired_cells", "demand", "spent"):
                delta = grid[metric] - control[metric]
                v, lo, hi = interval(delta)
                effects.append(
                    {
                        **dict(zip(KEY, key, strict=True)),
                        "compare": other[3],
                        "other_budget": other[4],
                        "metric": metric,
                        "difference": v,
                        "lo95": lo,
                        "hi95": hi,
                    }
                )
    gates = {}
    for cohort in ("confirm", "repeat"):

        def primary(r, cohort=cohort):
            return r["cohort"] == cohort and r["n"] == 256 and r["mixed"] and r["budget"] == "mid"

        comp = {
            r["compare"]: r
            for r in effects
            if primary(r) and r["other_budget"] == "mid" and r["metric"] == "robust_joint"
        }
        value = {r["arm"]: r["value"] for r in estimates if primary(r) and r["metric"] == "efficiency"}
        benefit = comp["fixed"]["difference"] >= 0.1 and comp["fixed"]["lo95"] > 0
        controls = all(comp[k]["difference"] > 0 for k in ("frozen", "again"))
        efficient = value["both"] > value["fixed"]
        gates[cohort] = {
            "benefit": benefit,
            "controls": controls,
            "efficiency": efficient,
            "passed": benefit and controls and efficient,
        }
    return summaries, estimates, effects, gates


def analyze(folder, out):
    out.mkdir(exist_ok=True, parents=True)
    metadata = lab.load(folder / "manifest.json")
    bank = lab.load(BANK)
    runs = []
    identities = []
    seen = {}
    with ExitStack() as stack:
        file = stack.enter_context(gzip.open(out / "windows.csv.gz", "wt", newline="", compresslevel=3))
        writer = None
        for group in COHORTS:
            specs = design(group)
            if metadata["groups"][group] == stationary(specs):
                specs = stationary(specs)
            if metadata["groups"][group] != specs or lab.load(folder / group / "failures.json"):
                raise ValueError("aborted or unpaired session")
            for s in specs:
                record = lab.load(folder / group / (s["id"] + ".json.gz"))
                if record["spec"] != s or record["cost"].get("exit") != 0:
                    raise ValueError("failed session")
                row, events, ids = summarize(record, bank)
                for k, levels in (
                    ("initial_sha", ("n", "mixed", "seed")),
                    ("stimulus_sha", ("n", "seed", "family")),
                ):
                    key = (k, *(s[a] for a in levels))
                    if seen.setdefault(key, row[k]) != row[k]:
                        raise ValueError("mismatched initial graph or stimulus")
                runs.append(row)
                identities.append(ids)
                if writer is None:
                    writer = csv.DictWriter(file, fieldnames=events[0], lineterminator="\n")
                    writer.writeheader()
                writer.writerows(events)
            print(group, "validated", len(specs), flush=True)
    summaries, estimates, effects, gates = contrasts(runs)
    for name, rows in (
        ("runs.csv.gz", runs),
        ("identities.csv.gz", identities),
        ("summary.csv", summaries),
        ("intervals.csv", estimates),
        ("effects.csv", effects),
    ):
        csv_write(out / name, rows)
    lab.save(out / "gates.json", gates)
    lab.save(out / "manifest.json.gz", metadata)
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    analyze(a.folder, a.out)
