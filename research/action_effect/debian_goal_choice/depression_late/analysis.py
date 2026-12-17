"""Audit unchanged acquisition and measure reversal following full acquisition."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..depression import analysis as early
from .capture import ARCHIVE, RESULTS, cases, original, run, sources


def analyze(bundle):
    require(bundle["sources"] == sources(), "different sources")
    history = runner.load(original.ARCHIVE)
    early.verify(history)
    controls = {(r["seed"], r["mode"]): r for r in history["records"]
                if r["arm"] == "chronological"}
    for record, (seed, arm, mode, request) in zip(bundle["records"], cases(), strict=True):
        prior = controls[seed, mode]
        require((record["seed"], record["arm"], record["mode"], record["request"]) ==
                (seed, arm, mode, runner.digest(request)), "wrong design")
        for key in ("cells", "contacts", "graph", "quorum", "before"):
            require(record[key] == prior[key], "different initial graph")
        for name in ("acquisition", "local"):
            require(record[name][:144] == prior[name][:144], "changed common history")
        for cp, ref in zip(record["checkpoints"], prior["checkpoints"], strict=True):
            require(cp["blocks"] == ref["blocks"], "inconsistent block number")
            if cp["blocks"] <= 48:
                require(cp == ref, "different initial probes")
            original.base.inspect_probes(cp["after"], request["job"])
        for episode, trace, (receipt, edits) in zip(request["job"]["episodes"],
                                                    record["acquisition"], record["local"], strict=True):
            original.base.native.verify_trace(trace, episode, False)
            require(receipt == episode["motor_ports"], "motor trace delivery mismatch")
            n_active = len({i for _, i in trace["features"]})
            expected = n_active * (16 - len(receipt)) if receipt and mode == "depression" else 0
            require(edits["eligible"] == expected, "wrong local input count")
    records = bundle["records"] + list(controls.values())
    points = list(early.rows(records))
    summary = list(early.summary(points))

    def hits(mode, stop, outcome):
        return sum(row[outcome] for row in points if row["mode"] == mode and
                   row["blocks"] == stop and row["arm"] == "late")

    acquired = hits("depression", 48, "normal")
    reversed_count = hits("depression", 96, "reverse")
    free = hits("free", 96, "reverse")
    quiet = sum(not r["before"][2]["plan"] for r in records) + sum(r["wait_quiet"] for r in points)
    n = len(records) + len(points)
    decision = {
        "seeds": 12, "acquired": acquired, "reversed": reversed_count,
        "free_reversed": free, "restored": hits("depression", 120, "normal"),
        "wait_quiet": quiet, "wait_probes": n,
        "passed": acquired == 12 and reversed_count >= 9 and reversed_count - free >= 3 and quiet == n,
    }
    return {"checkpoints": points, "summary": summary, "gate": [decision]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["write", "verify", "replay"])
    opt = parser.parse_args()
    saved = runner.load(ARCHIVE)
    tables = analyze(saved)
    if opt.command == "replay":
        require(saved["records"] == run()["records"], "replay differs")
    with TemporaryDirectory() as work:
        for name, entries in tables.items():
            dest = RESULTS / (name + ".csv")
            path = dest if opt.command == "write" else Path(work) / dest.name
            write(path, entries)
            if path != dest:
                require(path.read_bytes() == dest.read_bytes(), "changed table")
    print(tables["gate"][0])


if __name__ == "__main__":
    main()
