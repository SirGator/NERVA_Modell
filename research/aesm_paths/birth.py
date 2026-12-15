"""One row per child including children without arrivals or emissions."""
import argparse
from collections import defaultdict
from pathlib import Path

from neural_scaling import runner as lab
from .analyze import require, table
from .study import births


def trace(session, out, child, lineage):
    window, parent, edge, excitatory = lineage
    spikes = [t for k, t in out["spikes"] if k == child]
    limit = min(spikes, default=50 * 32000)
    early = [a for a in out["arrivals"] if a[0] == child and a[3] <= limit]
    require(all(a[1] == parent and a[2] == edge for a in early), "unexplained early source")
    require(all((a[4] > 0) == excitatory for a in early), "polarity")
    step = min((b[3] - a[3] for a, b in zip(early, early[1:])), default=None)
    require(step is None or step >= 6000, "pre-spike period")
    first = early[0][4] if early else None
    peak = max((a[4] for a in early), default=None)
    targets = sum(e[1] == child for e in out["end"]["contacts"])
    natural, muted = (sum(any(i == child for i, t in p["fired"]) for p in probes)
                      for probes in (out["probes"][:2], out["probes"][2:]))
    return dict(session=session, child=child, birth_window=window, founder=parent, edge=edge,
                excitatory=int(excitatory), first_amplitude=first, peak_amplitude=peak,
                arrivals_until_first=len(early), min_gap_us=step, first_us=min(spikes, default=None),
                spikes=len(spikes), outgoing=targets, probe_spikes_present=natural,
                muted_spikes_present=muted)


def analyze(folder, dest):
    manifest = lab.load(folder / "manifest.json.gz")
    require(manifest["jobs"] == dict(births()) and lab.load(folder / "failures.json") == {}, "design")
    children, runs, frames, costs = [], [], [], []
    groups, starts = defaultdict(list), {}
    for name, job in births():
        r = lab.load(folder / (name + ".json.gz"))
        out = r["result"]
        require(r["job"] == job and r["output_sha"] == lab.digest(out), "replay " + name)
        sha = lab.digest(out["start"])
        require(starts.setdefault(job["seed"], sha) == sha, "initial graph")
        kids = [trace(name, out, int(k), lineage) for k, lineage in out["children"].items()]
        children.extend(kids)
        require(len(kids) == sum(w["born"] for w in out["train"]), "missing birth")
        require(len(out["train"]) == 50 and len(out["probes"]) == 4, "window count")
        for i, w in enumerate(out["train"]):
            require(w["before"] + w["supplied"] == w["spent"] + w["after"] + w["discarded"]
                    and w["demand"] == w["shortage"] + w["spent"], "budget")
            frames.append(dict(session=name, window=i, **w))
        costs.append(dict(session=name, **r["cost"]))
        metrics = dict(born=len(kids), received=sum(bool(c["arrivals_until_first"]) for c in kids),
                       received_positive=sum(bool(c["arrivals_until_first"]) and c["excitatory"] for c in kids),
                       fired=sum(bool(c["spikes"]) for c in kids), spikes=len(out["spikes"]),
                       connected=sum(c["outgoing"] > 0 for c in kids),
                       probe_fired=sum(c["probe_spikes_present"] for c in kids),
                       muted_fired=sum(c["muted_spikes_present"] for c in kids),
                       pending=sum(p["travelling"] for p in out["probes"][2:]),
                       spent=sum(w["spent"] for w in out["train"]),
                       demand=sum(w["demand"] for w in out["train"]))
        groups[name.split("-")[0], job["starter"], job["maximum"]].append(metrics)
        runs.append(dict(session=name, initial_sha=sha, output_sha=r["output_sha"], **metrics))
    summary = []
    for (series, starter, maximum), rows in groups.items():
        require(len(rows) == 18, "unbalanced cohort")
        summary.append(dict(series=series, starter=starter, maximum=maximum, runs=len(rows),
                            **{k: sum(row[k] for row in rows) for k in rows[0]}))
    table(dest / "birth.csv", summary)
    table(dest / "birth_runs.csv.gz", runs)
    table(dest / "birth_windows.csv.gz", frames)
    table(dest / "birth_resources.csv.gz", costs)
    table(dest / "children.csv.gz", children)
    lab.save(dest / "birth_manifest.json.gz", manifest)
    print(len(runs), "sessions", len(children), "children", len(frames), "windows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    analyze(args.folder, args.dest)
