"""Descriptive post hoc diagnostic. Compare all recorded forecasters to all measured exits."""

import argparse
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import analysis, study
from .. import fixture


def coverage(episode, data):
    analysis.trajectory(episode, data)
    edges = data[0][episode["view"]][2]
    totals = Counter()
    for step in episode["steps"]:
        proposal = step["proposal"]
        cutoff = min((t for t in proposal["quorum_us"] if t is not None), default=43_000)
        for port, key in enumerate(episode["ports"]):
            observed = {addr for _, addr in edges[step["before"], key][1]}
            predicted = {addr for time, addr in proposal["forecast"][port] if time < cutoff}
            chosen = step["key"] == key
            totals.update(ports=1, available=int(bool(observed)), supported=int(bool(predicted)),
                          missed=int(bool(observed) and not predicted),
                          false_alarm=int(bool(predicted) and not observed),
                          exact_nonempty=int(bool(observed) and predicted == observed),
                          chosen_supported=int(chosen and bool(predicted)),
                          chosen_supported_effect=int(chosen and bool(predicted) and bool(observed)),
                          chosen_unsupported_effect=int(chosen and not predicted and bool(observed)))
    require(totals["ports"] == study.N * 4 and
            totals["supported"] - totals["false_alarm"] == totals["available"] - totals["missed"],
            "unbalanced diagnostic")
    return totals


def analyze():
    data = fixture.fixtures()
    observed = []
    panels = {}
    for seed in study.SEEDS:
        for record in runner.load(study.archive(seed))["episodes"]:
            arm, view = record["arm"], record["view"]
            if arm == "uniform":
                continue
            counts = coverage(record, data)
            panels.setdefault((view, arm), Counter()).update(counts)
            observed.append({"view": view, "arm": arm, "seed": seed, **counts})
    return observed + [{"view": view, "arm": arm, "seed": "all", **counts}
                       for (view, arm), counts in panels.items()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    path = study.OUT / "forecast_audit.csv"
    results = analyze()
    if args.command == "write":
        write(path, results)
    else:
        with TemporaryDirectory() as work:
            fresh = Path(work) / path.name
            write(fresh, results)
            require(path.read_bytes() == fresh.read_bytes(), "changed forecast summary")
