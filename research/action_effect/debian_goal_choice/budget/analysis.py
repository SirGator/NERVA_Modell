"""Cross-check free replays and apply the preregistered endpoint criterion."""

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
    require(bundle["sources"] == sources(), "source or reference mismatch")
    old = {r["seed"]: r for r in runner.load(REFERENCE)["records"]}
    starts = {}
    for case, record in zip(cases(), bundle["records"], strict=True):
        seed, arm, mode, request = case
        job = request["job"]
        require((record["seed"], record["arm"], record["mode"], record["request"]) ==
                (seed, arm, mode, runner.digest(request)), "protocol mismatch")
        require((record["cells"], record["contacts"], record["quorum"]) == (1952, 14608, 6),
                "graph dimensions changed")
        require(record["graph"] == old[seed]["graph"] and record["before"] == old[seed]["before"],
                "different initial graph or probe")
        base.inspect_probes(record["before"], job)
        control = old[seed]["arms"][arm]
        if mode == "free":
            require(not record["edits"] and record["acquisition"] == control["acquisition"],
                    "historical acquisition differs")
        for trace, episode in zip(record["acquisition"], job["episodes"], strict=True):
            base.native.verify_trace(trace, episode, False)
        start = record["acquisition"][:72], record["checkpoints"][0]
        require(starts.setdefault((seed, mode), start) == start, "unpaired initial acquisition")
        for blocks, cp, prior in zip(base.STOPS, record["checkpoints"], control["checkpoints"],
                                     strict=True):
            require(blocks == cp["blocks"] == prior["blocks"], "wrong probe time")
            base.inspect_probes(cp["after"], job)
            if mode == "free":
                require(cp["after"] == prior["after"], "historical probe differs")
            else:
                require(cp["highest"] <= 6.4, "budget exceeded")
        previous = 0
        for frame, limited, changed, removed in record["edits"]:
            require(previous < frame <= 360 and 0 < limited <= 768 and
                    0 < changed <= 16 * limited and removed > 0, "invalid projection")
            previous = frame


def tabulate(records):
    rows = []
    for r in records:
        seed, arm, mode = r["seed"], r["arm"], r["mode"]
        previous = 0
        for cp in r["checkpoints"]:
            blocks = cp["blocks"]
            stop = 3 * blocks
            changes = sum(t["changes"] for t in r["acquisition"][previous:stop])
            edits = [e for e in r["edits"] if previous < e[0] <= stop]
            row = base.score(seed, arm, blocks, cp["after"], changes)
            rows.append({
                "mode": mode, **row, "projection_windows": len(edits),
                "limited_rows": sum(e[1] for e in edits),
                "projected_weights": sum(e[2] for e in edits),
                "removed": sum(e[3] for e in edits),
                "plastic_mass": cp["total"], "largest_row": cp["highest"],
            })
            previous = stop
    return rows


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["mode"], row["arm"], row["blocks"]].append(row)
    for (mode, arm, blocks), part in groups.items():
        require(len(part) == 12, "wrong panel size")
        yield {
            "mode": mode, "arm": arm, "blocks": blocks, "n": len(part),
            **{metric: sum(t[metric] for t in part) for metric in
               ("normal", "reverse", "wait_quiet", "both_goals", "missing_goals",
                "segment_changes", "projection_windows", "limited_rows", "projected_weights")},
            "mean_removed": mean(t["removed"] for t in part),
            "mean_plastic_mass": mean(t["plastic_mass"] for t in part),
            "maximum_row": max(t["largest_row"] for t in part),
        }


def feedback_diagnostic(records):
    """Observed feature timings and motor quorums, post hoc and read only."""
    for r in records:
        for cp in r["checkpoints"]:
            for label, probe in zip(base.LABELS, cp["after"], strict=True):
                if label == "wait":
                    continue
                first, second = probe["features"]
                yield {
                    "seed": r["seed"], "arm": r["arm"], "mode": r["mode"],
                    "blocks": cp["blocks"], "goal": label,
                    "first": first[1], "second": second[1], "gap_us": second[0] - first[0],
                    "votes_a": probe["votes"]["a"], "votes_b": probe["votes"]["b"],
                    "choice": probe["choice"],
                }


def gate(rows, records):
    endpoints = {(t["seed"], t["mode"], t["arm"], t["blocks"]): t for t in rows}
    pairs = []
    for seed, arm in ((s, a) for s in base.SEEDS for a in base.ARMS):
        middle = "reverse" if arm == "reversal" else "normal"
        requirements = [(24, "normal"), (72, middle), (120, "normal")]
        pairs.append({"seed": seed, "arm": arm, **{
            mode: int(all(endpoints[seed, mode, arm, t][metric] for t, metric in requirements))
            for mode in MODES
        }})
    counts = {mode + "_" + arm: sum(p[mode] for p in pairs if p["arm"] == arm)
              for arm in base.ARMS for mode in MODES}
    quiet = sum(not r["before"][2]["plan"] for r in records) + sum(t["wait_quiet"] for t in rows)
    n = len(records) + len(rows)
    gain = counts["bounded_reversal"] - counts["free_reversal"]
    decision = {"seeds": len(base.SEEDS), **counts, "gain": gain, "quiet": quiet, "probes": n,
                "passed": min(counts["bounded_reversal"], counts["bounded_chronological"]) >= 9
                          and gain >= 3 and quiet == n}
    return pairs, decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["write", "verify", "replay"])
    args = parser.parse_args()
    saved = runner.load(ARCHIVE)
    verify(saved)
    if args.command == "replay":
        require(saved["records"] == run()["records"], "deterministic replay differs")
    rows = tabulate(saved["records"])
    pairs, decision = gate(rows, saved["records"])
    tables = {"checkpoints": rows, "summary": list(summarize(rows)),
              "paired": pairs, "gate": [decision],
              "features_exploratory": list(feedback_diagnostic(saved["records"]))}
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
