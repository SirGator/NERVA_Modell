"""Replay a relocated workbench frame with three receptor histories."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess

from baby0.state import atomic, fingerprint, load
from baby0.vm import require
from ndm_desktop.model import digest


def summary(rows):
    quorums = [sum(v is not None for v in row["quorum_us"]) for row in rows]
    return dict(first_quorums=quorums[0], first_action=rows[0]["action"],
                quorum_counts=dict(sorted(Counter(quorums).items())),
                actions=dict(sorted(Counter(r["action"] for r in rows).items())),
                last_quorums=quorums[-16:],
                last_actions=[r["action"] for r in rows[-16:]])


def compare(checkpoint, context, output, binary, windows):
    os.umask(0o077)
    require(windows > 0, "use a positive window count")
    report = load(context / "report.json")
    require(fingerprint(checkpoint) == report["model"], "probe checkpoint differs")
    captures = report["results"]
    require(len(captures) == 4, "expected two layouts and two cursor positions")
    current, previous = captures[0]["layout"], captures[-1]["layout"]
    positions = [tuple(row["xy"]) for row in captures if row["layout"] == current]
    require(current != previous and len(set(positions)) == 2, "invalid paired captures")
    indexed = {(row["layout"], tuple(row["xy"])): row for row in captures}

    def frame(index, label, xy):
        baseline = indexed[index, xy]
        path = context / f"layout-{index}" / label / "probe.rgb"
        require(digest(path.read_bytes()) == baseline["digest"], "changed captured frame")
        return path.resolve(), baseline

    output.mkdir(mode=0o700, parents=True)
    results = []
    for label, xy in zip(("current", "previous"), positions, strict=True):
        target, recorded = frame(current, label, xy)
        primer, _ = frame(previous, label, xy)
        common = dict(checkpoint=str(checkpoint.resolve()), frame=str(target),
                      width=1280, height=800, windows=windows)
        trials = {}
        for arm, prior in (("contrast", None), ("same-frame", target), ("previous-layout", primer)):
            plan = dict(common, prior=str(prior) if prior is not None else None)
            run = subprocess.run([binary.resolve(), "--probe-receptors"], input=json.dumps(plan),
                                 text=True, capture_output=True, check=True)
            rows = [json.loads(line) for line in run.stdout.splitlines()]
            require([row["step"] for row in rows] == list(range(report["checkpoint"] + 1,
                                                             report["checkpoint"] + windows + 1)),
                    "receptor probe changed the native clock")
            require(all(row["topology"] == recorded["topology"] for row in rows), "graph differs")
            trials[arm] = rows
            (output / f"{label}-{arm}.jsonl").write_text(run.stdout)
        require(all(recorded[key] == value for key, value in trials["contrast"][0].items()),
                "first control response differs from the guest probe")
        require(trials["contrast"] == trials["same-frame"], "stationary receptor control differs")
        results.append(dict(xy=xy, target=recorded["digest"], prior=indexed[previous, xy]["digest"],
                            arms={arm: summary(rows) for arm, rows in trials.items()}))
    atomic(output / "report.json", dict(model=report["model"], binary=fingerprint(binary),
                                        windows=windows, checkpoint=report["checkpoint"],
                                        results=results))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("context", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--windows", type=int, default=128)
    compare(**vars(parser.parse_args()))
