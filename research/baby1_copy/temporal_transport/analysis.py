"""Audit matched pulses, then score the prespecified receiver readout externally."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from .capture import (HERE, NOISE, STAGES, check_ref, panel, quorum,
                      regions, schedule, sources)


def addresses(trace, offset):
    """First spikes only, in receptor order. Keep a missing channel distinct."""
    return tuple(next((t for t, i in trace if i == offset + j), None) for j in (342, 344))


def score(query, own, rival, relative=False):
    if any(None in v for v in (query, own, rival)):
        return "missing"
    if relative:
        query, own, rival = [(v[1] - v[0],) for v in (query, own, rival)]
    distances = [sum(abs(a - b) for a, b in zip(query, ref, strict=True))
                 for ref in (own, rival)]
    if distances[0] == distances[1]:
        return "tie"
    return "correct" if distances[0] < distances[1] else "wrong"


def summaries(outcomes, keys):
    groups = defaultdict(list)
    for row in outcomes:
        groups[tuple(row[k] for k in keys)].append(row)
    for key, block in groups.items():
        row = dict(zip(keys, key, strict=True))
        row["n"] = len(block)
        for metric in ("absolute", "relative"):
            for status in ("correct", "tie", "missing", "wrong"):
                row[metric + "_" + status] = sum(t[metric] == status for t in block)
        yield row


def verify(record, historical, codes, index):
    ids = {k: record[k] for k in ("seed", "tile", "pointer")}
    require(all(v == historical[k] for k, v in ids.items()) and
            record["state"] == historical["state"], "wrong input state")
    require(record["noise_seed"] == 92700 + index, "wrong jitter seed")
    check_ref(historical, record["legacy"])
    require(not record["wait"]["spikes"], "nonempty wait control")
    trials = {}
    for trial, planned in zip(record["trials"], schedule(codes, 92700 + index), strict=True):
        require(all(trial[k] == v for k, v in planned.items()), "changed pulse design")
        spikes = trial["reply"]["spikes"]
        require(all(0 <= t <= 24000 and 0 <= i < 1951 for t, i in spikes), "invalid spike")
        require([(t, i) for t, i in spikes if i < 384] ==
                [(t, i) for t, i, _ in planned["pulses"]], "sensor response mismatch")
        slot = tuple(trial[k] for k in ("noise", "rep", "action", "dose"))
        trials[slot] = trial
    return ids, trials


def distinguish(ids, trials):
    for contrast, left, right in (
        ("early", ("a", "early"), ("b", "early")),
        ("merged", ("a", "merged"), ("b", "merged")),
        ("late", ("a", "late"), ("b", "late")),
        ("observed", ("a", "early"), ("b", "late")),
        ("a_late_vs_merged", ("a", "late"), ("a", "merged")),
        ("b_late_vs_merged", ("b", "late"), ("b", "merged")),
    ):
        a, b = [regions(trials["clean", 0, *key]["reply"]) for key in (left, right)]
        for stage in STAGES:
            def code(trace):
                return {"exact": sorted(trace),
                        "binned": sorted((t // 250, i) for t, i in trace),
                        "counts": sorted(i for _, i in trace),
                        "carriers": {i for _, i in trace}}
            x, y = code(a[stage]), code(b[stage])
            yield {**ids, "contrast": contrast, "stage": stage,
                   "first_n": len(a[stage]), "second_n": len(b[stage]),
                   "both_active": int(bool(a[stage] and b[stage])),
                   **{k: int(x[k] != y[k]) for k in x}}


def analyze(bundle):
    require(bundle["sources"] == sources(), "changed plan or source")
    comparisons, decisions, margins = [], [], []
    for index, (record, (old, codes)) in enumerate(zip(bundle["records"], panel(), strict=True)):
        ids, trials = verify(record, old, codes, index)
        comparisons.extend(distinguish(ids, trials))
        for (noise, rep, action, dose), trial in trials.items():
            reply = trial["reply"]
            templates = [addresses(trials["clean", 0, label, dose]["reply"]["spikes"], 768)
                         for label in (action, "a" if action == "b" else "b")]
            times = addresses(reply["spikes"], 768)
            decisions.append({
                **ids, "noise": noise, "rep": rep, "action": action, "dose": dose,
                "time_342": times[0], "time_344": times[1],
                "absolute": score(times, *templates), "relative": score(times, *templates, True),
                "changed_vs_early": int(reply["spikes"] != trials[noise, rep, action, "early"]["reply"]["spikes"]),
                "motor_quorums": sum(t is not None for t in quorum(regions(reply)["motor"])),
            })
            if noise == "clean":
                for t, cell, charge in trial["pulses"]:
                    direct = [evt for evt in reply["integration"]
                              if evt[0] == t + 630 and evt[1] == cell + 384]
                    require(len(direct) == 1, "missing relay integration")
                    _, _, amplitude, potential, threshold, ready, fired = direct[0]
                    margins.append({
                        **ids, "action": action, "dose": dose, "sensor": cell,
                        "time_us": t, "sensor_input": charge, "arrival_us": t + 630,
                        "net_batch": amplitude, "pre_potential": potential, "threshold": threshold,
                        "ready": ready, "fired": fired,
                    })
    comparison_groups = defaultdict(list)
    for row in comparisons:
        comparison_groups[row["contrast"], row["stage"]].append(row)
    stages = [{"contrast": condition, "stage": stage, "pairs": len(rows),
               **{k: sum(r[k] for r in rows) for k in
                  ("both_active", "exact", "binned", "counts", "carriers")}}
              for (condition, stage), rows in comparison_groups.items()]
    jitter = list(summaries(decisions, ("dose", "noise")))
    primary = [r for r in decisions if r["dose"] == "early" and r["noise"] == "j8"]
    states = list(summaries(primary, ("seed", "tile", "pointer")))
    passed = sum(r["absolute_correct"] * 4 >= 3 * r["n"] for r in states)
    correct = sum(r["absolute_correct"] for r in states)
    require(len(primary) == 18 * 2 * NOISE["j8"] and len(states) == 18, "wrong primary n")
    gates = [{"correct": correct, "decisions": len(primary), "states_pass": passed,
              "states": len(states), "passed": correct * 4 >= 3 * len(primary) and passed >= 12}]
    return {"stages": stages, "jitter": jitter, "primary": states, "gate": gates,
            "decisions": decisions, "relay": margins, "pairs": comparisons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE / "results")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    tables = analyze(runner.load(args.root / "observations.json.gz"))
    with TemporaryDirectory() as work:
        for key, table in tables.items():
            target = args.root / (key + ".csv")
            temp = Path(work) / target.name if args.verify else target
            write(temp, table)
            if args.verify:
                require(temp.read_bytes() == target.read_bytes(), f"mismatch: {key}")
    print(tables["gate"][0])


if __name__ == "__main__":
    main()
