"""External diagnostics on completed sessions. All trigger decisions remain in Rust."""
import argparse
import math
from collections import Counter, defaultdict
from pathlib import Path

from aesm_paths.analyze import require, table
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
import numpy as np
from .study import ARMS, design

N, FRAME = 128, 32000


def first_times(trial):
    times = {}
    for k, t in trial["spikes"]:
        times.setdefault(k, t)
    return times


def extra_probes(name, out, internal, data, result):
    for typ, orders in (("blank", ("none",)), ("blank64", ("none",)), ("stim64", ("XY","YX"))):
        branches = [out["follow"][tag][typ] for tag in ("intact", "outputs")]
        for tag, branch in zip(("intact","outputs"), branches):
            require(branch["mute"] == out["probes"][tag]["mute"], "follow-up lesion")
        for k in ("responses", "xor", "timing", "flying"):
            result[typ+"_"+k] = 0
        for order, full, cut in zip(orders, *(q["trials"] for q in branches), strict=True):
            a, b = first_times(full), first_times(cut)
            row = dict(responses=len(a.keys() & internal), xor=len((a.keys() ^ b.keys()) & internal),
                       timing=sum(a[k]!=b[k] for k in a.keys() & b.keys() & internal),
                       flying=cut["flying"])
            data["followup"].append(dict(name=name, probe=typ, order=order, **row,
                intact=lab.encode(full["spikes"]).decode(), outputs=lab.encode(cut["spikes"]).decode()))
            for k, value in row.items():
                result[typ+"_"+k] += value


def analyze_run(name, job, out, data):
    series, seed, family, arm = name.split("-")
    result = dict(series=series, seed=int(seed), family=int(family), arm=arm)
    require(out["cfg"]["budget"] == job["budget"] and len(out["train"]) == 50, "protocol")
    require(len(out["start"]["sites"]) == N and len(out["start"]["contacts"]) == 8 * N, "graph")
    before = N * job["budget"]["initial"]
    for i, win in enumerate(out["train"]):
        require(win["before"] == before and win["demand"] == win["spent"] + win["shortage"],
                "inconsistent account")
        require(before + win["supplied"] == win["spent"] + win["discarded"] + win["after"], "balance")
        before = win["after"]
        data["windows"].append(dict(name=name, window=i, **win))
    for k in ("spent", "shortage", "rejected", "born", "removed", "formed", "pruned", "spikes"):
        result[k] = sum(w[k] for w in out["train"])

    live = {k for k, *_ in out["end"]["sites"] if k >= N}
    edges = {e[0]: e for e in out["end"]["contacts"]}
    excitatory = {k for k, *_, inhibitory in out["start"]["sites"] if not inhibitory}
    children = {int(k): c for k, c in out["births"].items()}
    require(len(children) == len({c["parent"] for c in children.values()}) == result["born"], "slots")
    require(live <= children.keys() and len(live) + result["removed"] == len(children), "retirement")
    require(len(edges) == 8*N + result["formed"] - result["pruned"], "contact balance")
    arrivals, spikes, history = defaultdict(list), defaultdict(list), defaultdict(set)
    for k, t in out["spikes"]:
        spikes[k].append(t)
        history[k].add((t - 1) // FRAME)
    for k, src, edge, t, amp in out["arrivals"]:
        arrivals[k].append((src, edge, t, amp))
    require(arrivals.keys() <= children.keys() and {k for k in spikes if k >= N} <= children.keys(),
            "untracked child")
    starters = set()
    outgoing = Counter(e[1] for e in edges.values() if e[1] >= N)
    criteria = job["birth"]
    child_rows = []
    for k, c in children.items():
        window, parent, init = c["window"], c["parent"], c["initial"]
        require(c["exc"] == (parent in excitatory) and init[0][1] == parent, "parent")
        require(len(init) == len({e[1] for e in init}) == criteria["count"], "input count")
        for i, (edge, src, d, active, weight, delay) in enumerate(init):
            require(edge == init[0][0] + i and edge not in starters, "starter identity")
            require(src < N and (i == 0 or src in excitatory), "source polarity")
            require(active == (window in history[src]) and (active or not criteria["active_only"]), "activity")
            require(d <= criteria["radius"] + 1e-6 and abs(weight-job["weight"]) < 1e-6 and delay == 1000,
                    "physical starter")
            starters.add(edge)
        first = min(spikes[k], default=None)
        before = [(src, edge, t, a) for src, edge, t, a in arrivals[k] if first is None or t <= first]
        require(all((src, edge) in {(e[1], e[0]) for e in init} for src, edge, _, _ in before),
                "other contact before first spike")
        positive = [(src, t, a) for src, _, t, a in before if a > 0]
        require(first is None or (positive and first > (window+1)*FRAME), "unexplained spike")
        recent = {src:(t,a) for src,t,a in positive if first is not None and first-t <= 4000}
        span = amplitude = None
        if len(recent) == 3:
            times, heights = zip(*recent.values())
            span, amplitude = max(times)-min(times), min(heights)
        # A given source cannot emit twice within 400 us (refractory time 6 ms).
        sufficient = any(z[1]-x[1] <= 400 and len({x[0],y[0],z[0]}) == 3
                         and min(x[2],y[2],z[2]) >= 0.36
                         for x,y,z in zip(positive,positive[1:],positive[2:]))
        child_rows.append(dict(name=name, child=k, window=window, parent=parent, exc=int(c["exc"]),
            initial=lab.encode(init).decode(), birth_cost=16+sum(8+math.ceil(e[2]) for e in init),
            positive=int(bool(positive)), recent_sources=len(recent), first_us=first,
            first_span_us=span, first_min_amplitude=amplitude, sufficient=int(sufficient),
            fired=int(first is not None), living=int(k in live), with_output=int(outgoing[k]>0),
            outputs=outgoing[k]))
    data["children"].extend(child_rows)
    for k in ("exc", "birth_cost", "positive", "fired", "living", "with_output", "outputs","sufficient"):
        result[k] = sum(c[k] for c in child_rows)
    result["three_recent"] = sum(c["recent_sources"] == 3 for c in child_rows)
    result["sufficient_silent"] = sum(c["sufficient"] and not c["fired"] for c in child_rows)
    result["any_fired"] = int(result["fired"] > 0)
    result["in_flight"] = 0

    probes = out["probes"]
    mute = {k: v["mute"] for k, v in probes.items()}
    for group in mute.values():
        require(len(group) == len(set(group)) and set(group) <= edges.keys(), "intervention duplicate")
    require(not mute["intact"] and set(mute["natal"]) == starters & edges.keys(), "natal intervention")
    require(set(mute["outputs"]) == {e[0] for e in edges.values() if e[1] >= N}, "output intervention")
    require(set(mute["paired"]) <= set(mute["outputs"]), "paired intervention")
    result["pairs"] = len(mute["paired"])
    for a, b in zip(mute["paired"], mute["control"], strict=True):
        x, y = edges[a], edges[b]
        require(y[1] < N and x[2] == y[2] and y[1] in excitatory and children[x[1]]["exc"], "control")
        row = dict(name=name, target=x[2])
        for prefix, e in (("child", x), ("founder", y)):
            row[prefix+"_edge"] = e[0]
            row[prefix+"_source"] = e[1]
            row[prefix+"_windows"] = sum(w>=42 for w in history[e[1]])
            row[prefix+"_weight"], row[prefix+"_delay_us"], row[prefix+"_distance"] = e[3:]
        data["pairs"].append(row)
    internal = set(range(N))-set(job["ports"])
    result["saturated"] = result["silent"] = result["outputs_flying"] = 0
    for tag, probe in probes.items():
        result[tag+"_xor"] = result[tag+"_timing"] = result[tag+"_child"] = 0
        for direction, trial in enumerate(probe["trials"]):
            a = first_times(probes["intact"]["trials"][direction])
            b = first_times(trial)
            xor = len((a.keys() ^ b.keys()) & internal)
            timing = sum(a[k] != b[k] for k in a.keys() & b.keys() & internal)
            result[tag+"_xor"] += xor
            result[tag+"_timing"] += timing
            result[tag+"_child"] += len(b.keys() & live)
            result["in_flight"] += trial["flying"]
            if tag == "intact":
                result["responses"] = result.get("responses",0) + len(b.keys() & internal)
                result["saturated"] += len(b.keys() & internal) >= 0.9*len(internal)
                result["silent"] += not (b.keys() & internal)
            if tag == "outputs":
                result["outputs_flying"] += trial["flying"]
            data["probes"].append(dict(name=name, group=tag, order=("XY","YX")[direction],
                flying=trial["flying"], xor=xor, timing=timing, mute=lab.encode(mute[tag]).decode(),
                spikes=lab.encode(trial["spikes"]).decode()))
    result["any_xor"] = int(result["outputs_xor"] > 0)
    extra_probes(name, out, internal, data, result)
    return result


def summarize(rows, dest):
    summary, effects = [], []
    for series in ("one", "two"):
        runs = [r for r in rows if r["series"] == series]
        for arm in ARMS:
            group = [r for r in runs if r["arm"] == arm]
            require(len(group) == 18, "expected 18 paired sessions")
            summary.append(dict(series=series, arm=arm, sessions=len(group),
                **{k:sum(r[k] for r in group) for k in group[0] if k not in
                   ("seed","series","family","arm","initial_sha","primary_sha","output_sha")}))
        def matrix(arm, metric):
            return crossed([r for r in runs if r["arm"] == arm], lambda r:r[metric])
        for metric in ("fired", "outputs_xor"):
            delta = matrix("active",metric) - matrix("weak",metric)
            a, b = indices(delta.shape, 4000, 7819)
            avg = delta.mean()
            means = delta[a[:, :, None], b[:, None, :]].mean(axis=(1, 2))
            low, high = np.quantile(means, [0.025, 0.975])
            effects.append(dict(series=series, contrast="active-weak", metric=metric,
                                mean=avg, low=low, high=high))
    table(dest / "summary.csv",summary)
    table(dest / "effects.csv",effects)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    args.dest.mkdir()
    manifest = lab.load(args.folder / "manifest.json.gz")
    require(manifest["jobs"] == dict(design()) and lab.load(args.folder / "failures.json") == {}, "design")
    data, starts = defaultdict(list), {}
    for name, job in design():
        r = lab.load(args.folder / (name + ".json.gz"))
        out = r["result"]
        require(r["job"] == job and r["output_sha"] == lab.digest(out), "run identity")
        initial = lab.digest(out["start"])
        require(initial == starts.setdefault(job["seed"],initial), "unpaired network")
        row = analyze_run(name, job, out, data)
        primary = lab.digest({k:v for k,v in out.items() if k != "follow"})
        data["runs"].append(dict(**row, initial_sha=initial, primary_sha=primary, output_sha=r["output_sha"]))
        data["resources"].append(dict(name=name, **r["cost"]))
    summarize(data["runs"], args.dest)
    for tag, rows in data.items():
        table(args.dest / (tag+".csv.gz"),rows)
    lab.save(args.dest / "manifest.json.gz", manifest)


if __name__ == "__main__":
    main()
