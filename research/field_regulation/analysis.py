"""Offline transcript audit and per-session measurements on isolated probe copies."""

import argparse
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from fixed_vision.analysis import LAYERS, activity, require, separate
from local_vision.analysis import score
from neural_scaling import runner as lab
from selectivity.tables import write

from .main import design
from .study import STAGES, VIEWS, get


def audit(s, result):
    start, end = result["initial"], result["end"]
    params = result["parameters"]
    sites = start["sites"]
    require(
        len(sites) == len(params) == 256
        and sites == end["sites"]
        and len(start["contacts"]) == len(end["contacts"]) == 2048,
        "shape",
    )
    for x, y in zip(start["contacts"], end["contacts"], strict=True):
        require(
            x[:4] == y[:4] and x[5] == y[5] and abs(x[4] - 0.48) < 1e-6 and 0 <= y[4] <= 1,
            "topology",
        )
    require(s["arm"] != "frozen" or start == end, "frozen")
    for (j, x, y, z, _), (q, base, gain, tau) in zip(sites, params, strict=True):
        f = s["field"]
        expected = math.exp(-4 * x * x) * (
            0.9 + 0.1 * math.exp(-((y - 0.875) ** 2) - (z - 0.875) ** 2)
        )
        require(
            abs(q - expected) < 1e-6
            and abs(base - (1.0 - f["lower"] * (1 - q) + f["offset"] * q * q)) < 1e-6
            and abs(gain - f["gain"] * q * q) < 1e-6
            and abs(tau - 4000.0 - 6000 * (1.0 - q) * f["slow"]) < 0.002,
            "field",
        )
    contacts = {}
    if s["layout"] == "feedback":
        for tag, k in (("i", 2), ("c", 4)):
            contacts[tag] = [
                end["contacts"][8 * post + k + side] for post in range(128, 192) for side in (0, 1)
            ]
        for a, b in zip(contacts["i"], contacts["c"], strict=True):
            require(
                a[1] + 128 == b[1]
                and a[2:4] == b[2:4]
                and a[5] == b[5]
                and sites[a[1]][-1] == sites[b[1]][-1],
                "cut pairing",
            )
    currents = result["currents"]
    require(
        len(currents) == 18
        and all(
            len(row) == 64 and sum(row) > 0 and all(math.isfinite(x) and x >= 0 for x in row)
            for row in currents
        ),
        "afferent input",
    )
    for side in (0, 1):
        require(
            sum(currents[side]) < sum(currents[side + 2]) < sum(currents[side + 4])
            and currents[side] != currents[side + 6],
            "unchanged currents",
        )
    return contacts


def session(s, item, job, tags):
    result = item["result"]
    contacts = audit(s, result)
    config = {k: v for k, v in s.items() if k != "field"}
    base = np.array([p[1] for p in result["parameters"]])
    gain = np.array([p[2] for p in result["parameters"]])
    thresholds = np.asarray(result["thresholds"])
    require(thresholds.shape == (60, 256), "threshold count")
    trace = np.zeros(256)
    windows = []
    clock = 0
    training = Counter()
    observed = {layer: defaultdict(list) for layer in LAYERS}
    responses = {}
    empty = 0
    n_train = 0
    for i, (tag, f, e) in enumerate(zip(tags, job["frames"], result["rows"], strict=True)):
        phase, view, side = tag
        stats = e["stats"]
        require(
            clock == e["at"]
            and len(e["spikes"]) == stats["spikes"]
            and not any(
                stats[x]
                for x in (
                    "born",
                    "moved",
                    "removed",
                    "delay_changes",
                    "formed",
                    "pruned",
                    "masked",
                    "shortage",
                    "rejected",
                )
            ),
            "clock or edits",
        )
        require(not stats["weight_changes"] or job["plastic"] and not f["probe"], "probe learning")
        record = {
            "id": s["id"],
            "index": i,
            "phase": phase,
            "view": view,
            "side": side,
            "at": clock,
            "dose": sum(result["currents"][f["input"]]) if view else 0,
            "spikes": len(e["spikes"]),
            "arrivals": stats["arrivals"],
            "changes": stats["weight_changes"],
            "prior": sum(t < 1000 for t, j in e["spikes"]),
        }
        if f["probe"]:
            if not view:
                empty += len(e["spikes"])
            trial = activity(e)
            responses[phase, view, side] = trial
            for layer, r in zip(LAYERS, trial, strict=True):
                if view:
                    observed[layer][phase, view].append(r["code"])
                record[layer] = format(r["code"], "x")
                record[layer + "_active"] = r["active"]
                record[layer + "_spikes"] = r["spikes"]
                record[layer + "_first"] = r["latency"]
            if f["cut"] is not None:
                edges = contacts["c" if f["cut"] else "i"]
                counts = Counter(j for t, j in e["spikes"])
                record["muted"] = len(edges)
                record["muted_exc"] = sum(not result["end"]["sites"][edge[1]][-1] for edge in edges)
                record["muted_source_spikes"] = sum(counts[edge[1]] for edge in edges)
                if phase.startswith("late"):
                    record["muted_weight"] = sum(edge[4] for edge in edges)
        else:
            training.update(stats)
            clock += 32000
            # Reconstruct the local threshold independently from the spikes
            # of that cell only. No observation on a diagnostic fork enters.
            trace *= math.exp(-32000 / 1280000)
            for us, j in e["spikes"]:
                trace[j] += gain[j] * math.exp((us - 32000) / 1280000)
            snapshot = thresholds[n_train]
            record["error"] = float(np.max(np.abs(base + trace - snapshot)))
            require(record["error"] < 0.0001, "nonlocal or inconsistent threshold")
            for k, layer in enumerate(LAYERS):
                chunk = snapshot[k * 64 : k * 64 + 64]
                record[layer + "_min"] = float(chunk.min())
                record[layer + "_mean"] = float(chunk.mean())
                record[layer + "_max"] = float(chunk.max())
            n_train += 1
        windows.append(record)
    require(clock == result["sim_us"] == 1920000 and n_train == 60, "duration")
    scores = []
    for layer, hits in observed.items():
        for view in (*VIEWS, "one_two"):
            a, b = ("one", "two") if view == "one_two" else ("shift", view)
            data = score(hits, a, b)
            for name in ("stable", "acquired", "strict"):
                data[name] *= int(not empty)
            scores.append(dict(id=s["id"], layer=layer, view=view, **data))
    trials = []
    for side in (0, 1):
        row = {"id": s["id"], "side": side}
        for v in ("shift", "two"):
            for layer, i in zip(LAYERS, range(4), strict=True):
                values = [responses[p, v, side][i] for p in STAGES[1:]]
                for key in ("silent", "saturated", "active"):
                    row[f"{layer}_{v}_{key}"] = sum(r[key] for r in values)
        for stage in STAGES:
            row[stage] = int(
                all(
                    0 < responses[stage, v, side][i]["active"] < 58
                    for i in (0, 3)
                    for v in ("shift", "two")
                )
            )
        row["stable"] = int(not empty and all(row[x] for x in STAGES[1:]))
        trials.append(row)
    summary = next(r for r in scores if r["layer"] == "C" and r["view"] == "two")
    run = dict(
        **config,
        **s["field"],
        request_sha=item["request_sha"],
        output_sha=item["output_sha"],
        graph=lab.digest(result["initial"]),
        final=lab.digest(result["end"]),
        parameters=lab.digest(result["parameters"]),
        thresholds=lab.digest(result["thresholds"]),
        currents=lab.digest(result["currents"]),
        blank_spikes=empty,
        prior=sum(w["prior"] for w in windows),
        threshold_error=max(w.get("error", 0) for w in windows),
        max_threshold=float(thresholds.max()),
        sim_us=clock,
        **{k: training[k] for k in ("arrivals", "spikes", "weight_changes")},
        **{k: summary[k] for k in ("pre", "immediate", "rest", "late", "acquired", "strict")},
    )
    if contacts:
        for phase in ("rest", "late"):
            for label in ("i", "c"):
                p = phase + "_cut_" + label
                run[p + "_transfer"] = separate(observed["C"][p, "shift"], observed["C"][p, "two"])[
                    "passed"
                ]
                for layer in ("T", "C"):
                    run[p + "_" + layer + "_changed"] = sum(
                        observed[layer][p, v][k] != observed[layer][phase, v][k]
                        for v in ("shift", "two")
                        for k in (0, 1)
                    )
    return {
        "runs": [run],
        "windows": windows,
        "responses": trials,
        "scores": scores,
        "resources": [dict(id=s["id"], **item["cost"])],
    }


def analyze(folder, out):
    manifest = lab.load(folder / "manifest.json.gz")
    cfg = lab.load(out / "pilot/calibration.json")["choice"]
    jobs = list(design(cfg))
    require(
        manifest["jobs"] == jobs and not lab.load(folder / "failures.json"), "invalid experiment"
    )
    tables = defaultdict(list)
    topologies, inputs, starts = {}, {}, {}
    for s in jobs:
        item, job, tags = get(folder, s)
        measures = session(s, item, job, tags)
        run = measures["runs"][0]
        key = (s["seed"], s["family"], s["dose"])
        require(
            topologies.setdefault((s["seed"], s["layout"]), run["graph"]) == run["graph"]
            and inputs.setdefault((*key, s["field"]["nested"]), run["currents"]) == run["currents"],
            "unpaired graph or image",
        )
        prefix = lab.digest(item["result"]["rows"][:15])
        require(starts.setdefault((*key, s["model"]), prefix) == prefix, "pre-test disagreement")
        for table, data in measures.items():
            tables[table].extend(data)
    for table, data in tables.items():
        write(out / (table + ".csv.gz"), data)
    shutil.copyfile(folder / "manifest.json.gz", out / "manifest.json.gz")
    print({k: len(v) for k, v in tables.items()}, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    analyze(args.folder, args.output)
