"""External LR-0076 observer. Reads completed trials only, never calls Rust."""
import argparse
from collections import defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
from statistics import median

import numpy as np

from .run import SEEDS, SOURCES, digest, name, plans, write


def table(path, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = stream.getvalue().encode()
    path.write_bytes(gzip.compress(data, mtime=0) if path.suffix == ".gz" else data)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def census(g, sha):
    p = g["plan"]
    n, d = p["n"], p["degree"]
    sites = g["sites"]
    edges = g["contacts"]
    require(len(sites) == n and len(edges) == n*d, "census mismatch")
    mass = np.array([min(1, max(0, 2 * pos["x"] - 0.5)) for pos, _ in sites])
    weights = np.array([1 - mass, mass])
    pre, length, delay = np.array(edges).T
    pre = pre.astype(int)
    post = np.arange(n).repeat(d)
    require(np.all((pre >= 0) & (pre < n) & (pre != post)) and
            np.all(np.diff(np.sort(pre.reshape(n, d)), axis=1) > 0), "invalid topology")
    require(np.all(np.abs(delay - 1000 - length/g["speed"]) < 1.002), "inconsistent delay")
    contact = weights[:, pre] @ weights[:, post].T
    require(abs(contact.sum() - len(edges)) < 1e-6 and abs(weights.sum() - n) < 1e-8,
            "nonconserving partition")
    return dict(**p, side=g["side"], density=round(n/g["side"]**3, 5),
                decay=g["decay"], speed=g["speed"], inhibitory=sum(h for _, h in sites),
                synapses=len(edges), direct=int(((pre % 4 == 0) & (post % 4 == 1)).sum()),
                mean_length=round(float(length.mean()), 8), mean_delay_us=round(float(delay.mean()), 6),
                left=round(float(weights[0].sum()), 6), right=round(float(weights[1].sum()), 6),
                **{f"s_{k}": round(float(v), 6) for k, v in zip(("ll", "lr", "rl", "rr"), contact.flat)},
                wiring_sha256=digest(pre.astype("<u4").tobytes()), native_sha256=sha)


def compare(code, same, other):
    a, b = len(code ^ same), len(code ^ other)
    return int(bool(code and same and other and a < b)), a, b, int(same == other)


def observations(p, trials):
    dest = p["n"] // 4
    expected = {(s, g, r) for s in SOURCES for g in (600, 750) for r in (False, True)}
    look = {(t["source"], t["gap_us"], t["reverse"]): t for t in trials}
    require(len(trials) == len(expected) and set(look) == expected, "missing or repeated probe")
    codes = {}
    for key, t in look.items():
        s, g, rev = key
        inputs = {i: time for time, i in t["inputs"]}
        expected_first = {i for time, i in look[s, 600, False]["inputs"] if time == 0}
        require(len(expected_first) == dest // 2 and
                inputs == {i: (0 if (i in expected_first) ^ rev else g) for i in range(0, p["n"], 4)},
                "input pairing mismatch")
        require(all(0 <= z < 12000 and 0 <= i < p["n"] for z, i in t["spikes"]),
                "invalid observation")
        require({i: z for z, i in t["spikes"] if z <= 1000} == inputs, "early spike mismatch")
        distal = [(z, i) for z, i in t["spikes"] if i % 4 == 1]
        codes[key] = {"time": {(i, z // 1000) for z, i in distal}, "cell": {i for z, i in distal}}
    for key, t in sorted(look.items()):
        s, g, rev = key
        cells = len(codes[key]["cell"])
        distal = [z for z, i in t["spikes"] if i % 4 == 1]
        first = min(distal, default=None)
        arrival = t["first_arrival_us"]
        require((arrival is not None) == (t["distal_arrivals"] > 0) and
                (first is None or 1000 < arrival <= first), "arrival ordering mismatch")
        row = dict(**p, source=s, gap_us=g, reverse=rev,
                   spikes=len(t["spikes"]), distal_spikes=len(distal), distal_cells=cells,
                   distal_n=dest, silent=int(not cells), saturated=int(10*cells >= 9*dest),
                   arrivals=t["distal_arrivals"], first_arrival_us=arrival, first_spike_us=first,
                   spike_sha256=digest(json.dumps(t["spikes"], separators=(",", ":")).encode()))
        for mode, code in codes[key].items():
            stats = compare(code, codes[s, 600, rev][mode], codes[s, 600, not rev][mode])
            for metric, value in zip(("hit", "same", "other", "collision"), stats):
                row[f"{mode}_{metric}"] = value if g == 750 else None
        yield row


def label(p):
    return name(p).rsplit("-", 1)[0]


def aggregate(graphs, trials):
    grouped, wiring = defaultdict(list), defaultdict(list)
    for graph in graphs:
        wiring[label(graph)].append(graph)
    for t in trials:
        if t["gap_us"] == 750:
            grouped[label(t)].append(t)
    summary = []
    effects = {}
    for key, group in grouped.items():
        group.sort(key=lambda t: (t["seed"], t["source"], t["reverse"]))
        row = dict(condition=key, graphs=len(wiring[key]), probes=len(group))
        for col in ("left", "right", "s_lr", "direct", "mean_length", "mean_delay_us"):
            row[col] = round(sum(g[col] for g in wiring[key]) / len(wiring[key]), 6)
        for col in ("time_hit", "cell_hit", "silent", "saturated", "time_collision", "cell_collision"):
            row[col] = sum(t[col] for t in group)
            effects[key, col] = np.array([t[col] for t in group]).reshape(len(SEEDS), len(SOURCES), 2).mean(axis=2)
        # Exploratory after first readout. The active fraction separates
        # partially recruited networks even when both hit rates are at ceiling.
        activity = [t["distal_cells"] / t["distal_n"] for t in group]
        effects[key, "active"] = np.array(activity).reshape(len(SEEDS), len(SOURCES), 2).mean(axis=2)
        for col in ("first_spike_us", "first_arrival_us"):
            latency = [t[col] for t in group if t[col] is not None]
            row[f"n_{col}"] = len(latency)
            row[f"median_{col}"] = median(latency) if latency else None
        for col in ("distal_cells", "distal_n", "arrivals", "distal_spikes", "spikes"):
            row[col] = sum(t[col] for t in group)
        summary.append(row)
    return summary, effects


def contrasts(effects):
    rng = np.random.default_rng(7600)
    nets = rng.integers(len(SEEDS), size=(4000, len(SEEDS), 1))
    sources = rng.integers(len(SOURCES), size=(4000, 1, len(SOURCES)))

    def diff(a, b, col):
        delta = 100 * (effects[a, col] - effects[b, col])
        interval = np.percentile(delta[nets, sources].mean(axis=(1, 2)), [2.5, 97.5])
        return [round(float(z), 5) for z in [delta.mean(), *interval]]

    for a in dict.fromkeys(k for k, _ in effects):
        n, d, wiring, geometry, birth = a.split("-")
        controls = []
        if birth != "flat":
            controls.append(("birth", f"{n}-{d}-{wiring}-D-flat"))
        elif geometry != "V":
            other = "V" if geometry == "D" else "D"
            controls.append((geometry, f"{n}-{d}-{wiring}-{other}-flat"))
        if birth == "flat" and geometry in ("V", "D"):
            if wiring == "mixed":
                controls.append(("wiring", f"{n}-{d}-near-{geometry}-flat"))
            if d == "16":
                controls.append(("degree", f"{n}-8-{wiring}-{geometry}-flat"))
            if n != "256":
                controls.append(("size", f"256-{d}-{wiring}-V-flat"))
        for intervention, b in controls:
            row = dict(intervention=intervention, condition=a, control=b)
            for col in ("time_hit", "cell_hit", "silent", "saturated", "active"):
                for stat, x in zip(("pp", "lo", "hi"), diff(a, b, col)):
                    row[f"{col}_{stat}"] = x
            yield row


def analyze(folder, output):
    output.mkdir(parents=True)
    records = json.loads((folder / "executions.json").read_text())
    manifest = json.loads((folder / "manifest.json").read_text())
    require([r["plan"] for r in records] == list(plans()) == manifest["plans"], "design mismatch")
    graphs, trials, resources = [], [], []
    for record in records:
        p = record["plan"]
        raw = gzip.decompress((folder / f"{name(p)}.json.gz").read_bytes())
        require(record["status"] == 0 and digest(raw) == record["sha256"], "failed or corrupted execution")
        graph, runs = json.loads(raw)
        require(graph["plan"] == p, "graph mismatch")
        graphs.append(census(graph, record["sha256"]))
        trials.extend(observations(p, runs))
        resources.append(dict(name=name(p), **{k: record[k] for k in ("wall_s", "cpu_s", "peak_kib", "status")}))
    same = defaultdict(set)
    for g in graphs:
        same[g["n"], g["degree"], g["mixed"], g["seed"], g["birth"]].add(g["wiring_sha256"])
    require(all(len(s) == 1 for s in same.values()), "wiring changed with physical scaling")
    summary, effects = aggregate(graphs, trials)
    pairs = list(contrasts(effects))
    primary = next(r for r in pairs if r["condition"] == "1024-16-mixed-D-flat" and r["intervention"] == "D")
    require((len(summary), len(graphs), len(trials)) == (44, 264, 3168), "missing pilot observations")
    table(output / "trials.csv.gz", trials)
    table(output / "graphs.csv", graphs)
    table(output / "summary.csv", summary)
    table(output / "contrasts.csv", pairs)
    table(output / "costs.csv", resources)
    write(output / "manifest.json", {**manifest, "numpy": np.__version__, "observer_sha256": digest(Path(__file__).read_bytes())})
    print(json.dumps(primary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    analyze(args.folder, args.output)
