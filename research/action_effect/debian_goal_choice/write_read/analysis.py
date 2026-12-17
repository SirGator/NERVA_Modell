"""Audit genuine motor input times, compare control replays and score held forks."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..depression import analysis as early
from .capture import ARCHIVE, ARMS, MODES, RESULTS, cases, late, run, sources

base = late.original.base
ARRIVAL = 31_500


def timing(trace, received):
    early_count = sum(t < ARRIVAL for t, _ in trace["plan"])
    at = sorted(i for t, i in trace["plan"] if t == ARRIVAL)
    later = sum(t > ARRIVAL for t, _ in trace["plan"])
    clean = early_count == later == 0 and at == received
    return {
        "actions": int(bool(received)), "motor_packets": len(received),
        "early_frames": int(early_count > 0), "early_spikes": early_count,
        "at_spikes": len(at), "later_spikes": later,
        "wrong_at": int(at != received), "unclean": int(not clean),
    }


def audit(bundle):
    require(bundle["sources"] == sources(), "different sources")
    controls = {(r["seed"], r["arm"]): r
                for path in (late.ARCHIVE, late.original.ARCHIVE)
                for r in runner.load(path)["records"] if r["mode"] == "depression"}
    common = {}
    diagnostics = []
    for case, record in zip(cases(), bundle["records"], strict=True):
        seed, arm, mode, request = case
        job = request["job"]
        require((record["seed"], record["arm"], record["mode"], record["request"]) ==
                (seed, arm, mode, runner.digest(request)), "protocol mismatch")
        old = controls[seed, arm]
        for field in ("cells", "contacts", "quorum", "graph", "before"):
            require(record[field] == old[field], "graph or initial response changed")
        base.inspect_probes(record["before"], job)
        if mode == "reference":
            for key in ("acquisition", "local", "checkpoints"):
                require(record[key] == old[key], "historical trace mismatch")
        shared = (record["acquisition"][:144], record["local"][:144], record["checkpoints"][:5])
        require(common.setdefault((seed, mode), shared) == shared, "common acquisition differs")
        frozen = mode == "frozen"
        stats = defaultdict(int)
        for i, (trace, episode, (received, edits)) in enumerate(zip(
                record["acquisition"], job["episodes"], record["local"], strict=True), start=1):
            base.native.verify_trace(trace, episode, frozen)
            require(received == episode["motor_ports"], "missing motor delivery")
            n_active = len({j for _, j in trace["features"]})
            require(n_active == len(trace["features"]) == (2 if received else 0),
                    "outside the assumed two-feature family")
            expected = 0 if frozen else n_active * (16 - len(received))
            require(edits["eligible"] == expected and 0 <= edits["changed"] <= expected,
                    "wrong local intervention")
            for k, v in timing(trace, received).items():
                stats[k] += v
            if i in (144, 288, 360):
                diagnostics.append({"seed": seed, "mode": mode, "arm": arm, "end_block": i // 3,
                                    "frames": 144 if i <= 288 else 72, **stats})
                stats.clear()
        for cp, stop in zip(record["checkpoints"], base.STOPS, strict=True):
            require(cp["blocks"] == stop, "probe time differs")
            base.inspect_probes(cp["after"], job)
    return diagnostics


def decision(records, rows, activity):
    index = {(r["seed"], r["mode"], r["arm"], r["blocks"]): r for r in rows}
    pairs = []
    for seed in base.SEEDS:
        for arm in ARMS:
            outcome = "reverse" if arm == "late" else "normal"
            entry = {"seed": seed, "arm": arm}
            for mode in MODES:
                entry[mode] = int(all(index[seed, mode, arm, stop][metric] for stop, metric in
                                      [(48, "normal"), (96, outcome), (120, "normal")]))
            pairs.append(entry)
    joint = {f"{arm}_{mode}": sum(r[mode] for r in pairs if r["arm"] == arm)
             for arm in ARMS for mode in MODES}
    def hits(stop, metric):
        return sum(index[s, "separated", "late", stop][metric] for s in base.SEEDS)
    quiet = sum(not r["before"][2]["plan"] for r in records) + sum(r["wait_quiet"] for r in rows)
    checks = len(rows) + len(records)
    frozen = sum(t["normal"] + t["reverse"] for t in rows if t["mode"] == "frozen")
    dirty = sum(t["unclean"] for t in activity if t["mode"] in ("separated", "frozen"))
    initial = hits(48, "normal")
    gain = joint["late_separated"] - max(joint["late_reference"], joint["late_strong"])
    return pairs, {
        "seeds": len(base.SEEDS), **joint, "acquired": initial, "reversed": hits(96, "reverse"),
        "restored": hits(120, "normal"), "min_gain": gain, "wait_quiet": quiet,
        "wait_probes": checks, "frozen_pairs": frozen, "unclean_phase_frames": dirty,
        "passed": initial == 12 and gain >= 3 and quiet == checks and frozen == dirty == 0
                  and min(joint["late_separated"], joint["chronological_separated"]) >= 9,
    }


def activity_summary(diagnostics):
    groups = defaultdict(list)
    for r in diagnostics:
        groups[r["mode"], r["arm"], r["end_block"]].append(r)
    for (mode, arm, end), block in groups.items():
        yield {
            "mode": mode, "arm": arm, "end_block": end,
            **{key: sum(r[key] for r in block) for key in ("frames", *timing({"plan": []}, []))},
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["write", "verify", "replay"])
    opt = parser.parse_args()
    saved = runner.load(ARCHIVE)
    diagnostics = audit(saved)
    if opt.command == "replay":
        require(saved["records"] == run()["records"], "replay mismatch")
    rows = list(early.rows(saved["records"]))
    pairs, gate = decision(saved["records"], rows, diagnostics)
    tables = {"checkpoints": rows, "summary": list(early.summary(rows)), "paired": pairs,
              "gate": [gate], "timing": diagnostics, "timing_summary": list(activity_summary(diagnostics))}
    with TemporaryDirectory() as work:
        for name, entries in tables.items():
            dest = RESULTS / (name + ".csv")
            path = dest if opt.command == "write" else Path(work) / dest.name
            write(path, entries)
            if path != dest:
                require(path.read_bytes() == dest.read_bytes(), "changed table")
    print(gate)


if __name__ == "__main__":
    main()
