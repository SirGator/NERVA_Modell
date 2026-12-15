"""Fresh-data comparison of two externally fixed conduction clocks."""

import argparse
import shutil
from collections import defaultdict
from pathlib import Path

from link_learning.analysis import check, judge
from link_learning.effects import estimate, grid
from link_learning.schedule import assignments
from neural_scaling import runner as lab
from selectivity.tables import write

from .analysis import parse, readout
from .phase import design


def parse_phase(spec, record):
    result = parse(spec, record)
    groups, maps, _ = assignments(spec["family"])
    masks = [sum(1 << j for j in ports) for layer in groups for ports in layer]
    response = {}
    for p in result["probes"]:
        key = p["step"], p["start"], p["cue"], p["view"]
        spikes = [tuple(map(int, s.split(":"))) for s in p["events"].split()]
        answer, active = readout(spikes, masks, p["start"], 700, period=1800)
        response[key] = answer
        p.update({f"shift_{d}": hex(a) for d, a in enumerate(active, 1)})
    for cue in range(4):
        r = judge(dict(**spec, clock="shift"), maps, response, cue)
        target = masks[4 + r["y"]]
        r["same_target_y"] = int(
            all(
                (response[4, 0, cue, v][2] ^ response[4, 0, cue, "clean"][2]) & target == 0
                for v in ("cut", "sham")
            )
        )
        result["cases"].append(r)
    result["runs"][0]["shift_blank"] = sum(response[k, 0, 0, "empty"][0][0] >= 0 for k in range(5))
    return result


def analyze(raw, folder):
    jobs = list(design())
    check(
        not lab.load(raw / "failures.json") and jobs == lab.load(raw / "manifest.json.gz")["jobs"],
        "design",
    )
    tables = defaultdict(list)
    graphs, inputs, delays = {}, {}, {}
    for spec in jobs:
        parsed = parse_phase(spec, lab.load(raw / (spec["id"] + ".json.gz")))
        r = parsed["runs"][0]
        check(graphs.setdefault(r["seed"], r["graph"]) == r["graph"], "graph pairing")
        key = (r["seed"], r["family"])
        if r["condition"] == "dynamic":
            check(
                delays.setdefault(key, r["initial_delays"]) == r["initial_delays"], "delay pairing"
            )
        if r["condition"] != "lag1700" and r["arm"] not in ("delay_only", "permuted"):
            check(inputs.setdefault(key, r["job"]) == r["job"], "spike input pairing")
        for table, data in parsed.items():
            tables[table].extend(data)
    folder.mkdir(parents=True, exist_ok=True)
    for table, data in tables.items():
        write(folder / (table + ".csv.gz"), data)
    shutil.copyfile(raw / "manifest.json.gz", folder / "manifest.json.gz")
    data = defaultdict(list)
    for r in tables["cases"]:
        arm = r["arm"] if r["condition"] == "dynamic" else r["condition"]
        data[r["group"], arm, r["clock"]].append(r)
    summary, effects, gates = [], [], {}
    for (group, arm, clock), rs in data.items():
        check(len(rs) == 24, "follow-up denominator")
        fields = list(rs[0])[list(rs[0]).index("clean1") :]
        summary.append(
            dict(
                group=group,
                arm=arm,
                clock=clock,
                n=len(rs),
                **{f: sum(r[f] for r in rs) for f in fields},
            )
        )
    for group in ("confirm1", "confirm2"):

        def values(arm, clock, field="strict_prior", group=group):
            return grid(data[group, arm, clock], field)

        def effect(name, delta, threshold, group=group):
            est = estimate(delta)
            effects.append(dict(group=group, contrast=name, **est))
            if threshold is not None:
                gates[f"{group}_{name}"] = bool(est["mean"] >= threshold and est["lo"] > 0)

        shift = values("adaptive", "shift") - values("adaptive", "window")
        ledger = values("ledger", "shift") - values("ledger", "window")
        effect("adaptive_shift", shift, 0.25)
        effect("interaction", shift - ledger, 0.25)
        effect("lag1700_minus_2000", values("lag1700", "point") - values("base", "point"), 0.1)
        effect("fixed_shift", ledger, None)
        effect("cross_clock", values("adaptive", "shift") - values("ledger", "window"), None)
        for ctrl in ("delay_only", "permuted"):
            effect("shift_minus_" + ctrl, values("adaptive", "shift") - values(ctrl, "shift"), None)
        effect(
            "sham_minus_cut",
            values("adaptive", "shift", "sham") - values("adaptive", "shift", "cut"),
            None,
        )
    write(folder / "summary.csv", summary)
    write(folder / "effects.csv", effects)
    lab.save(folder / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("raw", type=Path)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    analyze(args.raw, args.folder)
