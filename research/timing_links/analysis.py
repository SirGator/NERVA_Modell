"""Audit LR-0080 at two fixed resolutions on each recorded sequence."""

import argparse
import csv
import gzip
import shutil
from collections import defaultdict
from pathlib import Path

from link_learning.analysis import check, judge
from link_learning.schedule import assignments, choice
from neural_scaling import runner as lab
from selectivity.tables import write

from .study import HERE, design, protocol

CLOCKS = {"point": 0, "window": 700}


def rows(path):
    with gzip.open(path, "rt") as fp:
        yield from csv.DictReader(fp)


def readout(spikes, groups, start, radius, period=1500):
    masks = []
    for d in (1, 2, 3):
        center = 1000 + d * period
        active = 0
        for us, cell in spikes:
            if abs(us - center) <= radius:
                active |= 1 << cell
        masks.append(active)
    counts = [[(mask & sites).bit_count() for sites in groups] for mask in masks]
    local = [choice(counts[d][4 * (start + d + 1) : 4 * (start + d + 2)]) for d in range(3 - start)]
    return (local, [choice(c) for c in counts], masks[0]), masks


def parse(spec, rec):
    result = rec["result"]
    out = result["reference"]
    task, tags = protocol(spec)
    task["src"] = out["src"]
    check(
        spec == rec["spec"]
        and rec["input_sha"] == lab.digest(task)
        and rec["output_sha"] == lab.digest(result)
        and not rec["cost"].get("reason"),
        spec["id"],
    )
    initial = result["delays"]
    check(
        len(initial) == len(out["src"]) == 16384
        and all(abs(d - 1500) <= task["spread"] for d in initial),
        "delay bounds",
    )
    adjustments = result["adjustments"]
    net_delta = [d - initial[idx] for idx, d in result["timing"]]
    check(
        len(adjustments) == 206
        and all(
            1200 <= d <= 1800 and d != initial[idx] and out["src"][idx] not in out["inh"]
            for idx, d in result["timing"]
        ),
        "invalid timing change",
    )
    check(task["policy"] == "adaptive" or (not any(adjustments) and not net_delta), "adaptive leak")
    job = task["job"]
    check(job["plastic"] or not out["changed"], "frozen")
    sites, maps, _ = assignments(spec["family"])
    groups = [sum(1 << cell for cell in ports) for layer in sites for ports in layer]
    answers = {name: {} for name in CLOCKS}
    clock = 0
    probes, windows, trials = [], [], []
    full = {}
    for tag, f, e in zip(tags, job["frames"], out["events"], strict=True):
        check(
            bool(tag) == f["probe"]
            and e["at"] == clock
            and all(0 < us <= 32000 and 0 <= c < 256 for us, c in e["spikes"]),
            "time",
        )
        check(not e["changes"] or (not tag and job["plastic"]), "probe learning")
        pulses = f["pulses"]
        sample = {
            "id": spec["id"],
            "at": clock,
            "inputs": len(pulses),
            "spikes": len(e["spikes"]),
            "arrivals": e["arrivals"],
        }
        if tag is None:
            windows.append(
                dict(**sample, changes=e["changes"], adjustments=adjustments[len(windows)])
            )
            clock += 32000
            continue
        step, start, cue, view = tag
        key = tag[:3]
        if view == "clean":
            full[key] = pulses
        if view == "omit":
            check(full[key][4:] == pulses, "unpaired omission")
        if view in ("cut", "sham"):
            check(full[key] == pulses and e["muted"] > 0 and len(f["cut"]) == 16, "unpaired cut")
        else:
            check(not f["cut"] and e["muted"] == 0, "unexpected cut")
        trial = dict(
            **sample,
            step=step,
            start=start,
            cue=cue,
            view=view,
            muted=e["muted"],
            muted_exc=e["muted_exc"],
            muted_weight=e["weight_sum"],
            source_spikes=sum(j in f["cut"] for _, j in e["spikes"]),
            events=" ".join(f"{us}:{cell}" for us, cell in e["spikes"]),
        )
        for name, radius in CLOCKS.items():
            ans, masks = readout(e["spikes"], groups, start, radius)
            answers[name][tag] = ans
            trial.update({f"{name}_{d}": hex(mask) for d, mask in enumerate(masks, 1)})
        probes.append(trial)
    check(clock == out["sim_us"] == 206 * 32000 and len(probes) == 133, "duration")
    run = dict(
        **spec,
        job=lab.digest(job),
        request=rec["input_sha"],
        output=lab.digest(out),
        full=rec["output_sha"],
        graph=lab.digest([out["src"], out["inh"]]),
        inh=len(out["inh"]),
        initial_delays=lab.digest(initial),
        min_us=min(initial),
        max_us=max(initial),
        sum_us=sum(initial),
        changed=len(out["changed"]),
        weights=lab.digest(out["changed"]),
        timing=lab.digest(result["timing"]),
        delayed=sum(d > 0 for d in net_delta),
        accelerated=sum(d < 0 for d in net_delta),
        total_delta_us=sum(net_delta),
        abs_delta_us=sum(map(abs, net_delta)),
        sim_us=clock,
        **{
            k: sum(r[k] for r in windows)
            for k in ("inputs", "spikes", "changes", "arrivals", "adjustments")
        },
    )
    run["train"] = lab.digest([e for t, e in zip(tags, out["events"], strict=True) if t is None])
    for name, response in answers.items():
        check(len(response) == 133, "probe count")
        run[name + "_blank"] = sum(response[k, 0, 0, "empty"][0][0] >= 0 for k in range(5))
        for i in range(4):
            r = judge(dict(**spec, clock=name), maps, response, i)
            target = groups[4 + r["y"]]
            r["same_target_y"] = int(
                all(
                    (response[4, 0, i, v][2] ^ response[4, 0, i, "clean"][2]) & target == 0
                    for v in ("cut", "sham")
                )
            )
            trials.append(r)
    return {
        "runs": [run],
        "cases": trials,
        "probes": probes,
        "windows": windows,
        "resources": [dict(id=spec["id"], **rec["cost"])],
    }


def references():
    archived = HERE.parent / "link_learning/results"
    runs, cases = {}, {}
    for group in ("one", "two"):
        for r in rows(archived / group / "runs.csv.gz"):
            if r["arm"] == "learn":
                runs[r["id"]] = r
        for r in rows(archived / group / "cases.csv.gz"):
            if r["arm"] == "learn":
                cases[r["id"], int(r["cue"])] = r
    check(len(runs) == 64 and len(cases) == 256, "anchor count")
    return runs, cases


def audit(tables):
    anchors, original_cases = references()
    graphs, delays, paired = {}, {}, {}
    for r in tables["runs"]:
        seed = r["seed"]
        key = (seed, r["family"])
        check(graphs.setdefault(seed, r["graph"]) == r["graph"], "graph changed")
        ds = (seed, r["min_us"], r["max_us"])
        check(delays.setdefault(ds, r["initial_delays"]) == r["initial_delays"], "delay change")
        if r["condition"] == "anchor":
            old = anchors.pop(r["id"])
            check(r["job"] == old["request"] and r["output"] == old["output"], "anchor mismatch")
        if r["condition"] == "dynamic" and r["arm"] == "ledger":
            check(paired[key, "spread300"]["full"] == r["full"], "wrapper mismatch")
        if r["condition"] == "jitter_test":
            check(
                paired[key, "base"]["train"] == r["train"]
                and paired[key, "base"]["weights"] == r["weights"],
                "probe leak",
            )
        if r["arm"] == "learn":
            paired[key, r["condition"]] = r
    for r in tables["cases"]:
        if r["condition"] == "anchor" and r["clock"] == "point":
            old = original_cases.pop((r["id"], int(r["cue"])))
            check(all(str(r[k]) == v for k, v in old.items()), "archived case mismatch")
    check(not anchors and not original_cases, "missing anchors")


def analyze(raw, folder):
    jobs = list(design())
    check(
        not lab.load(raw / "failures.json") and jobs == lab.load(raw / "manifest.json.gz")["jobs"],
        "design",
    )
    tables = defaultdict(list)
    for spec in jobs:
        parsed = parse(spec, lab.load(raw / (spec["id"] + ".json.gz")))
        for key, data in parsed.items():
            tables[key].extend(data)
    audit(tables)
    folder.mkdir(parents=True, exist_ok=True)
    for key, data in tables.items():
        write(folder / (key + ".csv.gz"), data)
    shutil.copyfile(raw / "manifest.json.gz", folder / "manifest.json.gz")
    print({k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    analyze(args.raw, args.folder)
