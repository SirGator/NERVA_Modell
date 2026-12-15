"""Validate all paired probes, then pool per-session measurements externally."""
import argparse
import csv
import gzip
import io
from collections import defaultdict
from pathlib import Path

import numpy as np
from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from .study import design

KEYS = ("series", "radius", "delay", "refill")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def table(file, rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    data = buf.getvalue().encode()
    file.write_bytes(gzip.compress(data, 9, mtime=0) if file.suffix == ".gz" else data)


def circuit(result, job):
    """Check balance, identity, reach, measured contacts and intervention eligibility."""
    original = {e[0] for e in result["start"]["contacts"]}
    require(len(original) == 1024, "incomplete initial network")
    present = original.copy()
    seen = original.copy()
    lengths, windows, early = {}, [], set()
    balance = 8192 if job["refill"] else 0
    for i, frame in enumerate(result["frames"]):
        s = frame["stats"]
        require(s["before"] == balance and s["spent"] + s["shortage"] == s["demand"], "account")
        if job["refill"]:
            require(s["before"] + s["supplied"] == s["spent"] + s["after"], "conservation")
        balance = s["after"]
        added = {k: d for k, _, _, d in frame["added"]}
        lost = set(frame["lost"])
        require(len(lost) == s["pruned"] and lost <= present, "pruning")
        require(len(added) == s["formed"] and not seen.intersection(added), "formation")
        require(all(0 <= d <= (job["radius"] or 0) for d in added.values()), "reach")
        if not job["delay"]:
            require(s["delay_changes"] == 0, "fixed delays")
        lengths.update(added)
        seen.update(added)
        present.difference_update(lost)
        present.update(added)
        if i == 11:
            early = present - original
        windows.append(dict(window=i, new_length=sum(added.values()),
                            new_far=sum(d >= 1.4 for d in added.values()), **s))
    final = {e[0]: e for e in result["end"]["contacts"]}
    require(len(windows) == 30 and present == final.keys(), "endpoint")
    surviving = early & present
    far = {k for k in early if lengths[k] >= 1.4}
    pairs = list(zip(result["far"], result["near"], strict=True))
    for group in ("far", "near"):
        require(len({x[0] for x in result[group]}) == len(pairs), "contact reused")
    for f, n in pairs:
        require(f[0] in far & surviving and n[0] in surviving and lengths[n[0]] <= 0.9,
                "invalid arm")
        require(f[1] == n[1] and f[:5] == final[f[0]][:5] and n[:5] == final[n[0]][:5],
                "source mismatch")
    stats = dict(far_xy=len(far), far_kept=len(far & surviving), pairs=len(pairs),
                 with_pair=int(bool(pairs)), end_s=len(present))
    for col in ("new_far", "formed", "pruned", "delay_changes", "demand", "spent", "shortage"):
        stats[col] = sum(w[col] for w in windows)
    for group in ("far", "near"):
        for j, field in enumerate(("weight", "delay_us", "attenuation"), 3):
            stats[group + "_" + field] = sum(e[j] for e in result[group])
        stats[group + "_impulse"] = sum(e[3] * e[5] for e in result[group])
    return stats, windows


def measurement(result, ports):
    output = defaultdict(int)
    start, xy, end = result["probes"]
    for i in range(2):
        before, after = dict(start[i]["gaps"]), dict(end[i]["gaps"])
        both = before.keys() & after.keys()
        output["pre_observed"] += len(before)
        output["post_observed"] += len(after)
        output["common"] += len(both)
        output["gap_pre_us"] += sum(before[k] for k in both)
        output["gap_post_us"] += sum(after[k] for k in both)
        active = set(map(int, end[i]["spikes"])) - ports
        for tag, probe in (("start", start[i]), ("xy", xy[i]), ("end", end[i]),
                           ("far", result["muted_far"][i]), ("near", result["muted_near"][i])):
            spikes = {int(k): min(v) for k, v in probe["spikes"].items() if int(k) not in ports}
            require(probe["stats"]["weight_changes"] == 0, "learning in probe")
            output[tag + "_active"] += len(spikes)
            output[tag + "_silent"] += int(not spikes)
            output[tag + "_saturated"] += int(len(spikes) * 10 >= 9 * (128 - len(ports)))
            output[tag + "_latency_us"] += min(spikes.values(), default=0)
            output[tag + "_latency_n"] += int(bool(spikes))
            if tag in ("far", "near"):
                output[tag + "_xor"] += len(active ^ spikes.keys())
                if not result[tag]:
                    require(probe == end[i], "empty intervention changed response")
    return output


def summary(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in KEYS)].append(row)
    require(len(groups) == 24, "factor coverage")
    for keys, sessions in groups.items():
        require(len(sessions) == 18, "cell size")
        m = crossed(sessions, lambda r: r["far_xor"] - r["near_xor"])
        a, b = indices(m.shape, 4000, 7709)
        means = m[a[:, :, None], b[:, None, :]].mean(axis=(1, 2))
        lo, hi = np.quantile(means, [0.025, 0.975])
        totals = {k: sum(r[k] for r in sessions) for k in sessions[0]
                  if k not in (*KEYS, "seed", "family", "initial_sha", "output_sha")}
        yield dict(**dict(zip(KEYS, keys)), sessions=len(sessions),
                   far_minus_near=float(m.mean()), low=float(lo), high=float(hi), **totals)


def analyze(folder, dest):
    dest.mkdir()
    manifest = lab.load(folder / "manifest.json.gz")
    require(manifest["jobs"] == dict(design()) and lab.load(folder / "failures.json") == {}, "design")
    rows, windows, usage, starts = [], [], [], {}
    for name, job in design():
        r = lab.load(folder / (name + ".json.gz"))
        out = r["result"]
        require(r["job"] == job and r["output_sha"] == lab.digest(out), "replay " + name)
        sha = lab.digest(out["start"])
        require(starts.setdefault(job["seed"], sha) == sha, "unpaired graph")
        info, steps = circuit(out, job)
        series, _, family, *_ = name.split("-")
        rows.append(dict(series=series, seed=job["seed"], family=int(family), radius=job["radius"] or 0,
                         delay=int(job["delay"]), refill=job["refill"] or "free",
                         initial_sha=sha, output_sha=r["output_sha"], **info,
                         **measurement(out, set(job["ports"]))))
        windows.extend(dict(session=name, **w) for w in steps)
        usage.append(dict(session=name, **r["cost"]))
    table(dest / "runs.csv.gz", rows)
    table(dest / "windows.csv.gz", windows)
    table(dest / "resources.csv.gz", usage)
    table(dest / "summary.csv", list(summary(rows)))
    lab.save(dest / "manifest.json.gz", manifest)
    print(len(rows), "sessions", len(windows), "windows", len(starts), "initial graphs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    analyze(args.folder, args.dest)
