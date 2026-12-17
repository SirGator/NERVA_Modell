"""Audit motor trace participation, compare against the original, then score externally."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from .capture import ARCHIVE, MODES, REFERENCE, RESULTS, base, cases, run, sources


def verify(bundle):
    require(bundle["sources"] == sources(), "different sources")
    controls = {r["seed"]: r for r in runner.load(REFERENCE)["records"]}
    common = {}
    for case, record in zip(cases(), bundle["records"], strict=True):
        seed, arm, mode, request = case
        job = request["job"]
        require((record["seed"], record["arm"], record["mode"], record["request"]) ==
                (seed, arm, mode, runner.digest(request)), "protocol mismatch")
        require((record["cells"], record["contacts"], record["quorum"]) == (1952, 14608, 6),
                "different anatomy or quorum")
        old = controls[seed]
        require(record["graph"] == old["graph"] and record["before"] == old["before"],
                "different initial graph or probe")
        base.inspect_probes(record["before"], job)
        control = old["arms"][arm]
        if mode == "free":
            require(record["acquisition"] == control["acquisition"], "reference traces differ")
        for trace, episode, (arrivals, updates) in zip(record["acquisition"], job["episodes"],
                                                      record["local"], strict=True):
            base.native.verify_trace(trace, episode, False)
            require(arrivals == episode["motor_ports"], "motor trace delivery mismatch")
            n_active = len({i for _, i in trace["features"]})
            expected = n_active * (16 - len(arrivals)) if arrivals and mode == "depression" else 0
            require(updates["eligible"] == expected and
                    0 <= updates["clipped"] <= updates["changed"] <= expected and
                    0 <= updates["removed"] <= 0.022001 * updates["changed"],
                    "incorrect depression count or magnitude")
        initial = record["acquisition"][:72], record["local"][:72], record["checkpoints"][0]
        require(common.setdefault((seed, mode), initial) == initial, "unpaired initial acquisition")
        for stop, cp, reference in zip(base.STOPS, record["checkpoints"], control["checkpoints"],
                                       strict=True):
            require(stop == cp["blocks"] == reference["blocks"], "wrong probe time")
            base.inspect_probes(cp["after"], job)
            if mode == "free":
                require(cp["after"] == reference["after"], "historical probe differs")


def rows(records):
    for record in records:
        seed, arm, mode = record["seed"], record["arm"], record["mode"]
        start = 0
        for cp in record["checkpoints"]:
            stop = 3 * cp["blocks"]
            changes = sum(t["changes"] for t in record["acquisition"][start:stop])
            edits = [info for _, info in record["local"][start:stop]]
            yield {
                "mode": mode, **base.score(seed, arm, cp["blocks"], cp["after"], changes),
                **{k: sum(e[k] for e in edits) for k in ("eligible", "changed", "clipped", "removed")},
            }
            start = stop


def summary(checkpoints):
    groups = defaultdict(list)
    for row in checkpoints:
        groups[row["mode"], row["arm"], row["blocks"]].append(row)
    for (mode, arm, blocks), part in groups.items():
        require(len(part) == 12, "wrong panel size")
        yield {
            "mode": mode, "arm": arm, "blocks": blocks, "n": len(part),
            **{metric: sum(t[metric] for t in part) for metric in
               ("normal", "reverse", "wait_quiet", "both_goals", "missing_goals",
                "segment_changes", "eligible", "changed", "clipped")},
            "mean_removed": mean(t["removed"] for t in part),
        }


def gate(checkpoints, records):
    points = {(t["seed"], t["mode"], t["arm"], t["blocks"]): t for t in checkpoints}
    paired = []
    for seed in base.SEEDS:
        for arm in base.ARMS:
            mid = "reverse" if arm == "reversal" else "normal"
            entry = {"seed": seed, "arm": arm}
            for mode in MODES:
                entry[mode] = int(all(points[seed, mode, arm, stop][metric]
                                      for stop, metric in [(24, "normal"), (72, mid), (120, "normal")]))
            paired.append(entry)
    joint = {mode + "_" + arm: sum(row[mode] for row in paired if row["arm"] == arm)
             for arm in base.ARMS for mode in MODES}
    def hits(mode, stop, metric="normal"):
        return sum(points[s, mode, "reversal", stop][metric] for s in base.SEEDS)
    quiet = sum(not r["before"][2]["plan"] for r in records) + sum(t["wait_quiet"] for t in checkpoints)
    n = len(records) + len(checkpoints)
    gain = joint["depression_reversal"] - joint["free_reversal"]
    acquired = hits("depression", 24)
    return paired, {
        "seeds": len(base.SEEDS), "acquired_free": hits("free", 24), "acquired": acquired,
        "reversed": hits("depression", 72, "reverse"), "restored": hits("depression", 120),
        **joint, "gain": gain, "wait_quiet": quiet, "wait_probes": n,
        "passed": acquired >= hits("free", 24) and gain >= 3 and quiet == n
                  and min(joint["depression_reversal"], joint["depression_chronological"]) >= 9,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["write", "verify", "replay"])
    args = parser.parse_args()
    saved = runner.load(ARCHIVE)
    verify(saved)
    if args.command == "replay":
        require(saved["records"] == run()["records"], "deterministic replay differs")
    checkpoints = list(rows(saved["records"]))
    paired, decision = gate(checkpoints, saved["records"])
    tables = {"checkpoints": checkpoints, "summary": list(summary(checkpoints)),
              "paired": paired, "gate": [decision]}
    with TemporaryDirectory() as work:
        for name, items in tables.items():
            dest = RESULTS / (name + ".csv")
            path = dest if args.command == "write" else Path(work) / dest.name
            write(path, items)
            if args.command != "write":
                require(path.read_bytes() == dest.read_bytes(), "changed table " + name)
    print(decision)


if __name__ == "__main__":
    main()
