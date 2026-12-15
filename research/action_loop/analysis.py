"""Recompute every probe from event sets. Statistics never enter the host."""

import argparse
import csv
import gzip
import io
from collections import Counter, defaultdict
from itertools import groupby, pairwise, product
from pathlib import Path
from statistics import mean

import numpy as np

from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, interval

from .study import SERIES, base, paired

END = 5_120_000
MS = 1000


def check(ok, why):
    if not ok:
        raise ValueError(why)


def write(folder, name, rows):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data = f.getvalue().encode()
    if name.endswith(".gz"):
        data = gzip.compress(data, 6, mtime=0)
    (folder / name).write_bytes(data)


def counts(fired, groups):
    return [len(group.intersection(fired)) for group in groups]


def wins(scores, v):
    return scores[v] >= 4 and all(scores[v] > x for d, x in enumerate(scores) if d != v)


def probes(j, r, key, tables):
    groups = list(map(set, j["sensors"]))
    ok = []
    old_final = []
    cut = []
    sham = []
    for p in r["checks"]:
        at = p["at"]
        ref = {row["offset"]: row for row in p["reads"] if row["root"] is None}
        check(set(ref) == {12000, 28000, 44000}, "missing control")
        intact = {(row["offset"], row["root"]): row for row in p["reads"] if row["cut"] is None}
        votes = defaultdict(list)
        for row in p["reads"]:
            m = row["root"]
            if m is None:
                continue
            delay = row["offset"]
            check(row["onset"] == intact[delay, m]["onset"], "different onset under cut")
            out = set(row["later"]) - set(ref[delay]["later"])
            v = j["coupling"][m]
            scores = counts(out, groups)
            emitted = (192 + m) in row["onset"]
            arm = "intact" if row["cut"] is None else "cut" if row["cut"] == m else "sham"
            success = int(emitted and wins(scores, v))
            prev = int(emitted and wins(scores, v ^ 1))
            votes[m, arm].append(success)
            if arm == "intact":
                votes[m, "opposite"].append(prev)
            tables["probes.csv.gz"].append(
                dict(
                    key,
                    us=at,
                    motor=m,
                    direction=v,
                    offset_us=delay,
                    path=arm,
                    fired=int(emitted),
                    copy_n=len(row["collateral"]),
                    later_n=len(row["later"]),
                    control_n=len(ref[delay]["later"]),
                    specific_n=len(out),
                    x_plus=scores[0],
                    x_minus=scores[1],
                    y_plus=scores[2],
                    y_minus=scores[3],
                    strict=success,
                )
            )

        def assess(path, votes=votes):
            check(all(len(votes[m, path]) == 3 for m in range(4)), "offset count")
            return [int(sum(votes[m, path]) >= 2) for m in range(4)]

        ok.append(assess("intact"))
        if at == END:
            cut = assess("cut")
            sham = assess("sham")
            old_final = assess("opposite")
    short = key["arm"] == "brief"
    check(
        [p["at"] for p in r["checks"]]
        == ([0, 320000, 640000] if short else [0, 1280000]) + [2560000, 3840000, END],
        "invalid checkpoints",
    )
    keep = [0, 0]
    for m, v in enumerate(j["coupling"]):
        axis = v // 2
        chain = [a[m] for a in ok]
        boundary = 1 + axis
        retained = int(not any(chain[:boundary]) and all(chain[boundary:]))
        keep[axis] += retained
        tables["actions.csv"].append(
            dict(
                key,
                motor=m,
                direction=v,
                history="".join(map(str, chain)),
                retained=retained if not short else "",
                cut=cut[m],
                sham=sham[m],
                opposite=old_final[m],
            )
        )
    return {
        "start": sum(ok[0]),
        "first": sum(ok[1]),
        "second": sum(ok[2]),
        "middle": sum(ok[-3]),
        "final": sum(ok[-1]),
        "new_a": keep[0] if not short else "",
        "new_b": keep[1] if not short else "",
        "joint": int(min(keep) > 0) if not short else "",
        "all_four": int(sum(keep) == 4) if not short else "",
        "cut": sum(cut),
        "sham": sum(sham),
        "opposite": sum(old_final),
    }


def habituation(j, r, key, tables):
    out = []
    for h in r["adaptation_test"] or []:
        v = h["source"]
        current = set(j["sensors"][v])
        fresh = set(j["sensors"][(v + 1) % 4])
        history = [len(current.intersection(row)) for row in h["series"]]
        repeat, change, recover = h["tests"]
        measures = {
            "early": mean(history[:4]),
            "late_repeat": mean(history[4:]),
            "again": len(current.intersection(repeat)),
            "switch": len(fresh.intersection(change)),
            "rest": len(current.intersection(recover)),
        }
        out.append(measures)
        tables["habituation.csv"].append(
            dict(key, source=v, **{f"tap{i + 1}": n for i, n in enumerate(history)}, **measures)
        )
    return {
        k: mean(d[k] for d in out) if out else ""
        for k in ("early", "late_repeat", "again", "switch", "rest")
    }


def weights(r):
    # Synapses are exported in stable ascending ID order.
    sums = Counter()
    for i, source in enumerate(r["sources"]):
        sums[source] += float(np.float32(0.065 if i < 192 * 48 else 0.013 if i < 196 * 48 else 1.7))
    now = sums.copy()
    for edge, w in r["changed"]:
        pre = r["sources"][edge]
        check(pre not in r["inhibitory"], "inhibitory learning")
        now[pre] += w - float(np.float32(0.065))
    return {
        "over3": sum(now[k] > 3 * v for k, v in sums.items()),
        "peak_ratio": max(now[k] / v for k, v in sums.items()),
    }


def trajectory(j, r, key, tables):
    events = r["decisions"]
    status = Counter(d["status"] for d in events)
    check(
        r["waits"] + sum(v for k, v in status.items() if k != "wait") == END // 500, "empty ticks"
    )
    check([d["motion"] for d in events if d["motion"]] == r["movements"], "tape mismatch")
    roots = [e for d in events for e in d["roots"]]
    check(roots == [e for e in r["spikes"] if e[1] >= 192], "motor emissions")
    check(j["playback"] is None or j["playback"] == r["movements"], "playback mismatch")
    groups = list(map(set, j["sensors"]))
    fired = defaultdict(set)
    for t, i in r["spikes"]:
        fired[t].add(i)
    checks = success = 0
    before = 0
    for phase, b in enumerate(r["intervals"], start=1):
        times = [e for e in events if before < e["at"] <= b["until"] and e["status"] == "move"]
        dirs = []
        hits = 0
        for e in times:
            ((t, root),) = e["roots"]
            v = j["coupling"][root - 192]
            check([t, v] == e["motion"] and v // 2 == j["axes"][phase - 1], "body wiring")
            dirs.append(v)
            hits += int(wins(counts(fired.get(t + 1500, ()), groups), v))
        changes = sum(a != b for a, b in pairwise(dirs))
        longest = max((len(list(g)) for _, g in groupby(dirs)), default=0)
        tables["phases.csv.gz"].append(
            dict(
                key,
                phase=phase,
                until_us=b["until"],
                axis=j["axes"][phase - 1],
                owned=len(dirs),
                naturally_predicted=hits,
                pairs=max(0, len(dirs) - 1),
                changes=changes,
                longest=longest,
                directions="".join(map(str, dirs)),
                spikes_cumulative=b["spikes"],
                motions_cumulative=b["motions"],
                weight_events_cumulative=b["changes"],
            )
        )
        before = b["until"]
        checks += len(dirs)
        success += hits
    check(checks == status["move"], "motion metrics")
    return {
        "spikes": len(r["spikes"]),
        "arrivals": r["arrivals"],
        "weight_events": r["changes"],
        "changed": len(r["changed"]),
        "motor_spikes": len(roots),
        "waits": r["waits"],
        "conflicts": status["conflict"],
        "other_axis": status["rail"],
        "blocked": status["held"],
        "busy": status["busy"],
        "detached": status["detached"],
        "movements": len(r["movements"]),
        "pending": sum(t + j["feedback_us"] > END for t, _ in r["movements"]),
        "owned": checks,
        "natural": success,
        "spike_sha": lab.digest(r["spikes"]),
        "motor_sha": lab.digest(roots),
        "body_sha": lab.digest(r["movements"]),
    }


def stats(rows, series, tables):
    groups = defaultdict(list)
    for row in rows:
        groups[row["arm"]].append(row)
    baseline = groups["loop"]

    def compare(metric, arm, ref, test, source="loop"):
        lhs = crossed(groups[source], ref)
        rhs = crossed(groups[arm], test)
        avg, lo, hi = interval(lhs - rhs)
        tables["effects.csv"].append(
            {
                "series": series,
                "metric": metric,
                "arm": arm,
                "pairs": lhs.size,
                "source": source,
                "reference": lhs.mean(),
                "comparison": rhs.mean(),
                "mean_difference": avg,
                "low": lo,
                "high": hi,
            }
        )
        return avg, lo

    required = ["frozen", "foreign", "late", "blocked", "aa"]
    passed = sum(a["joint"] for a in baseline) >= 9
    for group in groups:
        if group != "brief":
            delta, low = compare("joint", group, lambda a: a["joint"], lambda b: b["joint"])
            if group in required:
                passed &= delta >= 0.25 and low > 0
        compare("final", group, lambda a: a["final"] / 4, lambda b: b["final"] / 4)
    d, _ = compare("sham_minus_cut", "loop", lambda a: a["sham"] / 4, lambda a: a["cut"] / 4)
    compare(
        "mirror_minus_opposite",
        "mirror",
        lambda a: a["final"] / 4,
        lambda b: b["opposite"] / 4,
        "mirror",
    )
    habit_pass = True
    for metric, a, b in (
        ("decline", "early", "late_repeat"),
        ("rebound", "switch", "again"),
        ("recovery", "rest", "again"),
    ):

        def score(row, a=a, b=b):
            return (row[a] - row[b]) / 16

        avg, _ = compare(metric, "no_adapt", score, score)
        habit_pass &= avg > 0
    bykey = {(row["seed"], row["family"]): row for row in baseline}
    for row in rows:
        ref = bykey[row["seed"], row["family"]]
        row["spikes_within10"] = int(abs(row["spikes"] - ref["spikes"]) <= ref["spikes"] * 0.10)
        row["motors_within10"] = int(
            abs(row["motor_spikes"] - ref["motor_spikes"]) <= ref["motor_spikes"] * 0.10
        )
        row["identical_motor_times"] = int(row["motor_sha"] == ref["motor_sha"])
    tables["gates.csv"].append(
        {
            "series": series,
            "sessions": len(baseline),
            "joint": sum(a["joint"] for a in baseline),
            "acquisition": int(passed),
            "copy_effect": int(d >= 0.25),
            "adaptation": int(habit_pass),
            "matching": sum(a["spikes_within10"] * a["motors_within10"] for a in groups["foreign"]),
        }
    )


def analyze(root, out):
    out.mkdir(exist_ok=True, parents=True)
    tables = defaultdict(list)
    for series, ranges in SERIES.items():
        folder = root / series
        manifest = lab.load(folder / "manifest.json.gz")
        check(not lab.load(folder / "failures.json"), "failed trial")
        check(len(manifest["jobs"]) == 216, "incomplete series")
        rows = []
        for seed, family in product(*ranges):
            stem = f"{seed}-{family}-"
            baseline = lab.load(folder / (stem + "loop.json.gz"))
            control = baseline["result"]
            job = base(seed, family)
            jobs = {"loop": job, **paired(job, family, control["movements"])}
            for arm, j in jobs.items():
                record = baseline if arm == "loop" else lab.load(folder / (stem + arm + ".json.gz"))
                key = {"series": series, "seed": seed, "family": family, "arm": arm}
                r = record["result"]
                check(record["job"] == manifest["jobs"][stem + arm] == j, "configuration")
                check(lab.digest(r) == record["output_sha"], "result checksum")
                for k in ("sources", "branches", "inhibitory"):
                    check(r[k] == control[k], "different anatomy")
                if arm == "yoked":
                    for k in ("spikes", "checks", "changed", "movements", "changes"):
                        check(r[k] == control[k], f"detached mismatch: {k}")
                if arm == "frozen":
                    check(not r["changed"] and not r["changes"], "frozen learning")
                if arm == "quiet":
                    check(not r["spikes"] and not r["movements"], "motion without input or drive")
                if arm == "blocked":
                    check(not r["movements"], "motion without body")
                rows.append(
                    dict(
                        key,
                        **trajectory(j, r, key, tables),
                        **probes(j, r, key, tables),
                        **habituation(j, r, key, tables),
                        **weights(r),
                        output_sha=record["output_sha"],
                    )
                )
                tables["costs.csv"].append(dict(key, **record["cost"]))
        stats(rows, series, tables)
        tables["sessions.csv.gz"].extend(rows)
        lab.save(out / (series + ".json.gz"), manifest)
    for name, data in tables.items():
        write(out, name, data)
    print(tables["gates.csv"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    analyze(args.folder, args.out)
