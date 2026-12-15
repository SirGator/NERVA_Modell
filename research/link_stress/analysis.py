"""Prespecified LR-0083 follow-up. Every comparison uses identical seeds and backgrounds."""

import argparse
import shutil
from collections import defaultdict
from pathlib import Path

import numpy as np

from link_learning.analysis import check, judge
from link_learning.effects import grid
from link_learning.schedule import assignments
from neural_scaling import runner as lab
from neural_scaling.fit_models import indices
from selectivity.tables import write
from timing_links.analysis import CLOCKS, readout

from .study import design, protocol


def parse(s, r, anchors):
    out = r["result"]["reference"]
    task, tags = protocol(s, out["src"])
    check(
        s == r["spec"]
        and lab.digest(task) == r["request"]
        and lab.digest(r["result"]) == r["output"]
        and not r["cost"].get("reason"),
        "record mismatch",
    )
    initial = r["result"]["delays"]
    check(
        len(initial) == len(out["src"]) == 16384
        and not r["result"]["timing"]
        and all(abs(t - 1500) <= task["spread"] for t in initial),
        "delays",
    )
    check(s["arm"] != "frozen" or not out["changed"], "frozen")
    sites, maps, _ = assignments(s["family"], s["overlap"])
    groups = [sum(1 << j for j in g[: 16 - s["overlap"]]) for row in sites for g in row]
    check(
        sum(v.bit_count() for v in groups) == sum(groups).bit_count() == 16 * (16 - s["overlap"]),
        "exclusive",
    )
    answers = {name: {} for name in CLOCKS}
    clock = 0
    probes, windows = [], []
    full = {}
    for t, f, e in zip(tags, task["job"]["frames"], out["events"], strict=True):
        check(
            bool(t) == f["probe"]
            and e["at"] == clock
            and all(0 < u <= 32000 and 0 <= c < 256 for u, c in e["spikes"]),
            "time",
        )
        check(not e["changes"] or not t and task["job"]["plastic"], "probe learning")
        pulses = f["pulses"]
        sample = {
            "id": s["id"],
            "at": clock,
            "inputs": len(pulses),
            "spikes": len(e["spikes"]),
            "arrivals": e["arrivals"],
            "changes": e["changes"],
        }
        if t is None:
            windows.append(sample)
            clock += 32000
            continue
        step, start, cue, v = t
        if v == "clean":
            full[t[:3]] = pulses
        if v == "omit":
            check(full[t[:3]][4:] == pulses, "unpaired cue")
        if v in ("cut", "sham"):
            check(
                len(f["cut"]) == 16 - s["overlap"] and pulses == full[t[:3]] and e["muted"] > 0, "cut"
            )
        row = dict(
            **sample,
            step=step,
            start=start,
            cue=cue,
            view=v,
            muted=e["muted"],
            muted_exc=e["muted_exc"],
            muted_weight=e["weight_sum"],
            events=" ".join(f"{u}:{j}" for u, j in e["spikes"]),
        )
        for name, radius in CLOCKS.items():
            ans, masks = readout(e["spikes"], groups, start, radius)
            answers[name][t] = ans
            row.update({name + str(i): hex(m) for i, m in enumerate(masks, 1)})
        probes.append(row)
    check(clock == out["sim_us"] == 206 * 32000 and len(probes) == 133, "duration")
    graph = lab.digest([out["src"], out["inh"]])
    for key, value in [
        (s["seed"], graph),
        ((s["seed"], s["condition"]), lab.digest(initial)),
        ((s["seed"], s["family"], s["condition"], s["overlap"]), lab.digest(out["events"][:25])),
    ]:
        check(anchors.setdefault(key, value) == value, "unpaired state")
    run = dict(
        **s,
        request=r["request"],
        output=r["output"],
        graph=graph,
        delay_hash=lab.digest(initial),
        sim_us=clock,
        changed=len(out["changed"]),
        **{k: sum(w[k] for w in windows) for k in ("inputs", "spikes", "arrivals", "changes")},
    )
    cases = [judge(dict(**s, clock=name), maps, a, i) for name, a in answers.items() for i in range(4)]
    return {
        "cases": cases,
        "probes": probes,
        "windows": windows,
        "runs": [run],
        "resources": [dict(id=s["id"], **r["cost"])],
    }


def estimate(x):
    a, b = indices(x.shape, 4000, 8309)
    lo, hi = np.quantile(x[a[:, :, None], b[:, None, :]].mean(axis=(1, 2)), [0.025, 0.975])
    return {"mean": float(x.mean()), "lo": float(lo), "hi": float(hi)}


def evaluate(tables, folder):
    summary, effects = [], []
    gates = {}
    costs = defaultdict(list)
    for r in tables["probes"]:
        if r["view"] in ("cut", "sham"):
            costs[r["id"], r["view"]].append(r)
    for series in ("A", "B"):
        for clock in CLOCKS:
            ctx = {"series": series, "clock": clock}
            groups = defaultdict(list)
            for c in tables["cases"]:
                if c["series"] == series and c["clock"] == clock:
                    groups[c["overlap"], c["condition"], c["lag"], c["arm"]].append(c)
            check(len(groups) == 11, "missing arm")
            for (o, t, lag, arm), data in groups.items():
                check(grid(data, "strict_prior").shape == (4, 3) and len(data) == 48, "crossing")
                m = dict(
                    **ctx,
                    overlap=o,
                    condition=t,
                    lag=lag,
                    arm=arm,
                    cases=len(data),
                    **{
                        k: sum(r[k] for r in data)
                        for k in (
                            "strict_prior",
                            "strict",
                            "clean4",
                            "omit4",
                            "cut",
                            "sham",
                            "same_y",
                            "all16_clean",
                        )
                    },
                )
                for v in ("cut", "sham"):
                    sub = [r for name in sorted({c["id"] for c in data}) for r in costs[name, v]]
                    check(len(sub) == 48, "path denominator")
                    m.update(
                        {
                            v + "_" + k: sum(r[k] for r in sub)
                            for k in ("muted", "muted_exc", "muted_weight")
                        }
                    )
                summary.append(m)

            def value(o=4, t="compound", lag=1700, arm="learn", field="strict_prior", data=groups):
                return grid(data[o, t, lag, arm], field)

            target = value()
            result = {"minimum": bool(target.mean() >= 0.25)}
            for key, x in [
                ("lag", target - value(lag=2000)),
                ("frozen", target - value(arm="frozen")),
                ("scramble", target - value(arm="scramble")),
                ("break1", target - value(arm="break1")),
                ("path", value(field="sham") - value(field="cut")),
                ("interaction", target - value(lag=2000) - value(o=0) + value(o=0, lag=2000)),
                ("clean_only", value(field="clean4") - value(lag=2000, field="clean4")),
            ]:
                est = estimate(x)
                effects.append(dict(**ctx, contrast=key, **est))
                if key not in ("interaction", "clean_only"):
                    result[key] = est["mean"] >= 0.1 and est["lo"] > 0
            if clock == "window":
                gates[series] = result
    gates["pass"] = all(all(v.values()) for v in gates.values())
    write(folder / "summary.csv", summary)
    write(folder / "effects.csv", effects)
    lab.save(folder / "gates.json", gates)


def analyze(raw, folder):
    folder.mkdir(parents=True)
    jobs = list(design())
    check(
        not lab.load(raw / "failures.json") and jobs == lab.load(raw / "manifest.json.gz")["jobs"],
        "design",
    )
    tables = defaultdict(list)
    anchors = {}
    for s in jobs:
        parsed = parse(s, lab.load(raw / (s["id"] + ".json.gz")), anchors)
        for key, data in parsed.items():
            tables[key].extend(data)
    for key, data in tables.items():
        write(folder / (key + ".csv.gz"), data)
    shutil.copyfile(raw / "manifest.json.gz", folder / "manifest.json.gz")
    evaluate(tables, folder)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("results", type=Path)
    args = p.parse_args()
    analyze(args.raw, args.results)
