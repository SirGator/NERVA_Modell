"""Reconstruct every autonomous transition from the physical frame and signed receptors."""

import argparse
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import study
from .. import analysis as audit, fixture


def verify_training(episode, original):
    mode, seed, ports = (episode[k] for k in ("arm", "seed", "ports"))
    require(ports == study.engine.binding(seed), "wrong motor binding")
    if mode == "uniform":
        require(not episode["training"] and episode["init"] is None, "control used a native episode")
        return None, None
    require(episode["init"] == {"op": "init", "cells": 11_165, "contacts": 1_208_092,
                                "read_us": 43_000, "frame_us": 64_000, "ports": 4}, "graph differing")
    schedule = study.warm(seed, original)
    for n, (row, (image, key)) in enumerate(zip(episode["training"], schedule, strict=True), 1):
        port = ports.index(key)
        pulse = original[2][image, key][1]
        request = {"op": "experience", "motor": port, "pulses": pulse, "tonic": original[1][image]}
        require(row["input"] == runner.digest(request), "warmup changed")
        audit.verify_receipt(request, row["receipt"], n, mode == "frozen")
    require(len(schedule) == 168 and not pulse and image == original[0], "unexpected startup state")
    return port, pulse


def trajectory(episode, data):
    mode, seed, view, ports = (episode[k] for k in ("arm", "seed", "view", "ports"))
    last_port, last_pulses = verify_training(episode, data[0]["original"])
    state, tonic, edges = data[0][view]
    names = {physical: data[2][source] for source, physical in data[1][view].items()}
    previous, previous_key = None, None
    selected = study.Random(seed ^ 0x6E34BA18)
    seen, visited, documents = {state}, set(), set()
    totals = Counter()
    rows = []
    require(len(episode["steps"]) == study.N, "truncated autonomous trajectory")
    for n, row in enumerate(episode["steps"], 1):
        reply, receipt = row["proposal"], row["receipt"]
        quiet = no_candidate = changes = None
        if mode == "uniform":
            key = selected.choice(fixture.KEYS)
            require(reply is None and receipt is None, "uniform control used native motor output")
        else:
            require(reply["op"] == "propose" and receipt["op"] == "feedback", "invalid loop transaction")
            audit.verify_probe({"trace_motor": last_port, "trace": last_pulses}, reply, 168 + n)
            winner = audit.action(reply)
            key = "wait" if winner == "wait" else ports[winner]
            quiet = int(not any(reply["forecast"]))
            no_candidate = int(winner != "wait" and not reply["forecast"][winner])
            changes = receipt["changes"]
        end, signal = study.next_state(edges, state, key)
        require((row["step"], row["before"], row["key"], row["after"], row["tonic"], row["effect"]) ==
                (n, state, key, end, runner.digest(tonic[state]), runner.digest(signal)), "nonphysical trace")
        if mode != "uniform":
            audit.verify_receipt({"op": "feedback", "motor": winner, "pulses": signal}, receipt,
                                 168 + n, mode == "frozen")
            last_port, last_pulses = winner, signal
        moved = end != state
        adjacent = previous is not None and previous != state
        reversible = adjacent and any(edges[state, a][0] == previous for a in fixture.KEYS)
        returned = adjacent and moved and end == previous
        require(not returned or reversible, "unavailable reverse route")
        counts = {"effective": int(moved), "wait": int(key == "wait"),
                  "inactive": int(key != "wait" and not moved),
                  "repeated_ineffective": int(key != "wait" and previous_key == key and
                                              previous == state and not moved),
                  "opportunities": int(reversible), "returned": int(returned),
                  "productive_repeat": int(adjacent and moved and not returned and previous_key == key),
                  "new": int(end not in seen)}
        totals.update(counts)
        if mode != "uniform":
            totals.update(no_forecast=quiet, unsupported_action=no_candidate, changes=changes)
        rows.append({"seed": seed, "view": view, "arm": mode, "step": n, "before": names[state],
                     "key": key, "after": names[end], "no_forecast": quiet, "unsupported_action": no_candidate,
                     "changes": changes, **counts})
        seen.add(end)
        if moved:
            visited.add((state, end))
        if names[end].count("/") == 2:
            documents.add(names[end].rsplit("/", 1)[0])
        previous, state, previous_key = state, end, key
    require(sum(totals[k] for k in ("effective", "inactive", "wait")) == study.N and
            len(seen) == 1 + totals["new"], "denominator changed")
    result = {"seed": seed, "view": view, "arm": mode, "n": study.N,
              "states": len(seen), "edges": len(visited), "documents": len(documents), **totals}
    return result, rows


def gates(grouped):
    index = {(r["seed"], r["view"], r["arm"]): r for r in grouped}
    require(len(index) == len(grouped) == 32, "unbalanced cohort")
    aggregate = []
    report, effects = {}, []
    for view in study.VIEWS:
        panel = []
        visible = {}
        for arm in study.ARMS:
            summary = Counter()
            for seed in study.SEEDS:
                row = index[seed, view, arm]
                summary.update({k: v for k, v in row.items() if k not in ("seed", "view", "arm")})
            visible[arm] = summary["effective"]
            aggregate.append({"view": view, "arm": arm, **summary,
                              "return_ratio": (summary["returned"] / summary["opportunities"]
                                               if summary["opportunities"] else None)})
        for seed in study.SEEDS:
            own = index[seed, view, "gated"]
            gains = {other: own["states"] - index[seed, view, other]["states"] for other in study.ARMS[1:]}
            effects_one = {other + "_effects": own["effective"] - index[seed, view, other]["effective"]
                           for other in study.ARMS[1:]}
            panel.append({"seed": seed, "view": view, "win": int(min(gains.values()) > 0),
                          **gains, **effects_one})
        medians = {arm: median(r[arm] for r in panel) for arm in study.ARMS[1:]}
        wins = sum(r["win"] for r in panel)
        effects.extend(panel)
        report[view] = {"wins": wins, "median_state_gains": medians, "effects": visible,
                        "passed": wins >= 3 and min(medians.values()) >= 2
                        and visible["gated"] == max(visible.values())}
    return {"views": report, "passed": all(item["passed"] for item in report.values())}, effects, aggregate


def check():
    data = fixture.fixtures()
    sources = study.sources()
    samples, totals = [], []
    for seed in study.SEEDS:
        bundle = runner.load(study.archive(seed))
        require(bundle["sources"] == sources and bundle["host"] == study.BINARY, "changed sources")
        episodes = bundle["episodes"]
        require([(r["seed"], r["view"], r["arm"]) for r in episodes] ==
                list(product((seed,), study.VIEWS, study.ARMS)), "unmatched set")
        for episode in episodes:
            summary, rows = trajectory(episode, data)
            totals.append(summary)
            samples.extend(rows)
            if episode["arm"] in ("gated", "cut"):
                require(episode["training"] == episodes[0]["training"], "different active exposures")
    report, deltas, aggregated = gates(totals)
    return report, {"steps.csv.gz": samples, "sessions.csv": totals, "summary.csv": aggregated, "deltas.csv": deltas}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    report, tables = check()
    with TemporaryDirectory() as work:
        for name, rows in tables.items():
            path = study.OUT / name
            if args.command == "write":
                write(path, rows)
            else:
                rebuilt = Path(work) / name
                write(rebuilt, rows)
                require(path.read_bytes() == rebuilt.read_bytes(), "changed table: " + name)
    gate_file = study.OUT / "gates.json"
    if args.command == "write":
        runner.save(gate_file, report)
    else:
        require(runner.load(gate_file) == report, "changed gates")
    print(report)


if __name__ == "__main__":
    main()
