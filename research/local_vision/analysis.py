"""Identity-preserving external measurement and archive validation."""

import argparse
from collections import Counter
from pathlib import Path

from fixed_vision.analysis import LAYERS, activity, require, separate
from neural_scaling import runner as lab
from selectivity.tables import write

from .study import STAGES, VIEWS, design, request


def exclusive(pair, side):
    return pair[side] & ~pair[1 - side]


def score(hits, ref, view):
    data = {}
    for phase in STAGES:
        target = hits[phase, view]
        value = separate(hits[phase, ref], target)
        data[phase] = value["passed"]
        data[phase + "_separated"] = separate(target, target)["passed"]
        data[phase + "_hamming"] = value["hamming"]
        data[phase + "_collision"] = value["collision"]
    data.update({k: v for k, v in value.items() if k.startswith(("x_", "y_"))})
    previously = 0
    for v in (ref, view):
        previously |= hits["pre", v][0] | hits["pre", v][1]
    kept = []
    for side in range(2):
        retained = None
        for phase in ("rest", "late"):
            for v in (ref, view):
                now = exclusive(hits[phase, v], side)
                retained = now if retained is None else retained & now
        kept.append(retained)
        data["xy"[side] + "_maintained"] = retained.bit_count()
        data["xy"[side] + "_new_bits"] = (retained & ~previously).bit_count()
    data["gain"] = int(not data["pre"] and data["rest"])
    data["lost"] = int(data["pre"] and not data["rest"])
    data["stable"] = int(data["rest"] and data["late"] and all(kept))
    data["acquired"] = int(not data["pre"] and data["stable"])
    data["strict"] = int(data["acquired"] and all(x & ~previously for x in kept))
    return data


def session(spec, item):
    job, tags = request(spec)
    result = item["result"]
    require(
        item["spec"] == spec
        and tags == item["tags"]
        and lab.digest(job) == item["request_sha"]
        and lab.digest(result) == item["output_sha"]
        and not item["cost"].get("reason"),
        "trial identity",
    )
    start, end = result["initial"], result["end"]
    require(
        len(start["sites"]) == 256
        and start["sites"] == end["sites"]
        and len(start["contacts"]) == len(end["contacts"]) == 2048,
        "fixed shape",
    )
    excitatory = 0
    for x, y in zip(start["contacts"], end["contacts"], strict=True):
        require(x[:4] == y[:4] and x[5] == y[5], "fixed timing")
        inhibited = start["sites"][x[1]][-1]
        excitatory += int(not inhibited)
        require(
            abs(x[4] - (0.64 if inhibited and spec["mode"] == "inhibit" else 0.48)) < 1e-6,
            "initial weights",
        )
    require(
        result["short_term_edges"] == (excitatory if spec["mode"] == "depress" else 0),
        "depression count",
    )
    if not job["plastic"]:
        require(start == end, "unexpected plasticity")
    current = result["currents"]
    require(
        len(current) == 16 and all(len(row) == 64 and sum(row) > 0 for row in current),
        "input shape",
    )
    for k in (0, 1):
        require(
            sum(current[k]) < sum(current[k + 2]) < sum(current[k + 4]), "identical added currents"
        )
    windows = []
    clock = 0
    training = Counter()
    hits = {layer: {} for layer in LAYERS}
    for i, ((phase, view, side), (probe, index), event) in enumerate(
        zip(tags, job["frames"], result["rows"], strict=True)
    ):
        stats = event["stats"]
        require(stats["spikes"] == len(event["spikes"]) and event["at"] == clock, "clock or count")
        require(
            not any(
                stats[k]
                for k in (
                    "formed",
                    "pruned",
                    "delay_changes",
                    "born",
                    "removed",
                    "moved",
                    "shortage",
                    "rejected",
                )
            ),
            "unexpected edit or mask",
        )
        if probe or not job["plastic"]:
            require(not stats["weight_changes"], "learning during control")
        if not probe:
            training.update(stats)
            clock += 32000
        win = {
            "id": spec["id"],
            "index": i,
            "stage": phase,
            "view": view,
            "side": side,
            "at": event["at"],
            "dose": 0 if index is None else sum(current[index]),
            "prior": sum(t < 1000 for t, j in event["spikes"]),
            "arrivals": stats["arrivals"],
            "spikes": stats["spikes"],
            "updates": stats["weight_changes"],
        }
        for layer, state in zip(LAYERS, activity(event), strict=True):
            win[layer] = format(state["code"], "x")
            for key in ("active", "latency", "spikes"):
                win[layer + "_" + key] = state[key]
            if probe:
                hits[layer].setdefault((phase, view), []).append(state["code"])
        windows.append(win)
    require(clock == result["sim_us"] == 1920000, "duration")
    levels = {}
    for phase, (at, gain, num), target in zip(
        STAGES, result["release"], (0, 768000, 1152000, 1920000), strict=True
    ):
        require(at == target and 0 <= gain <= 1 and 0 <= num <= excitatory, "resource bounds")
        if spec["mode"] != "depress":
            require(gain == 1.0 and num == 0, "unexpected release")
        levels[phase + "_min_gain"] = gain
        levels[phase + "_depleted"] = num
    scores = []
    for layer, table in hits.items():
        for view in (*VIEWS, "one_two"):
            a, b = ("one", "two") if view == "one_two" else ("shift", view)
            scores.append(dict(**spec, layer=layer, view=view, **score(table, a, b)))
    row = dict(
        **spec,
        **levels,
        excitatory=excitatory,
        **{k: training[k] for k in ("weight_changes", "spikes", "arrivals")},
        topology=lab.digest([start["sites"], [x[:4] for x in start["contacts"]]]),
        initial=lab.digest(start),
        final=lab.digest(end),
        currents=lab.digest(current),
        request_sha=item["request_sha"],
        output_sha=item["output_sha"],
    )
    return row, windows, scores


def analyze(folder, out):
    out.mkdir(exist_ok=True, parents=True)
    manifest = lab.load(folder / "manifest.json.gz")
    jobs = list(design(manifest["jobs"][0]["series"] == "single"))
    require(
        manifest["jobs"] == jobs and not lab.load(folder / "failures.json"),
        "incomplete study",
    )
    sessions, costs, windows, results = [], [], [], []
    topologies, inputs, pre = {}, {}, {}
    for spec in jobs:
        item = lab.load(folder / (spec["id"] + ".json.gz"))
        row, events, metrics = session(spec, item)
        key = spec["seed"], spec["family"]
        require(
            topologies.setdefault(key[0], row["topology"]) == row["topology"]
            and inputs.setdefault(key, row["currents"]) == row["currents"],
            "unpaired graph or image",
        )
        prefix = lab.digest(item["result"]["rows"][:12])
        require(
            pre.setdefault((*key, spec["series"], spec["mode"]), prefix) == prefix,
            "unpaired baseline",
        )
        sessions.append(row)
        costs.append(dict(id=spec["id"], **item["cost"]))
        windows.extend(events)
        results.extend(metrics)
    for name, rows in (
        ("runs", sessions),
        ("windows", windows),
        ("trials", results),
        ("costs", costs),
    ):
        write(out / (name + ".csv.gz"), rows)
    lab.save(out / "manifest.json.gz", manifest)
    print(
        len(sessions),
        "verified,",
        len(windows),
        "windows,",
        len(results),
        "layer comparisons",
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    opts = p.parse_args()
    analyze(opts.folder, opts.output)
