"""Externally score real laps, keeping the static fixture outside the live loop."""

import argparse
from collections import Counter
from csv import DictReader
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from ..affordance_policy import study as policy
from . import capture as run


def sources(saved):
    require(saved["sources"] == run.sources() and saved["revision"] == run.REVISION
            and saved["host"] == runner.load(run.COMPATIBILITY)["compatible_host"], "source drift")


def compressed(decision, physical, response):
    proposal = decision["proposal"]
    receipt = response["receipt"]
    return {"step": physical["step"], "before": physical["before"], "after": physical["after"],
            "action": physical["action"], "input_count": len(response["pulse"]),
            "proposal": runner.digest(proposal) if proposal else None,
            "receipt": runner.digest(receipt) if receipt else None}


def transition(edges, before, key):
    return (before, []) if key == "wait" else edges[before, key]


def calibration(data):
    sources(data)
    session, = data["sessions"]
    require(session["seed"] == run.CHECK, "wrong calibration seed")
    published = {h["mode"]: h for h in runner.load(policy.ARCHIVE)["histories"]
                 if h["seed"] == run.CHECK}
    start, tonic, edges = policy.load_fixture()
    records = iter(session["records"])
    require(next(records) == {"kind": "start", "cold": start}, "wrong guest start")
    previous = start
    for mode in ("frozen", "copy_off"):
        require(next(records) == {"kind": "arm", "mode": mode}, "wrong calibration arm")
        for key in (*run.RESET, "wait"):
            row = next(records)
            target, _ = transition(edges, previous, key)
            require(row["action"] == key and row["before"] == previous and row["after"] == target,
                    "calibration preparation failed")
            run.deliver(row)
            previous = target
        init = next(records)
        require(previous == start and init["graph"] == published[mode]["init"], "changed graph or entry")
        for expected in published[mode]["rows"][:8]:
            decision, physical, response = next(records), next(records), next(records)
            run.deliver(physical)
            target, pulses = transition(edges, previous, physical["action"])
            require(decision["tonic"] == tonic[previous] and response["pulse"] == pulses and
                    compressed(decision, physical, response) == expected, "non-exact pilot")
            previous = target
    require(list(records) == [{"kind": "complete"}], "unplanned control events")


def schedule(seed):
    modes, horizon = run.design(seed)
    yield {"kind": "start"}
    for mode in modes:
        yield {"kind": "arm", "mode": mode}
        for action in run.RESET:
            yield {"kind": "prepare", "action": action}
        yield {"kind": "idle", "action": "wait"}
        yield {"kind": "init"}
        for step in range(1, horizon + 1):
            for kind in ("decision", "physical", "response"):
                yield {"kind": kind, "step": step}
    yield {"kind": "complete"}


def verify_hardware(row):
    if not row:
        return False
    try:
        run.deliver(row)
    except (ValueError, KeyError, TypeError):
        return False
    return row["elapsed_us"] > 0


def proposal_check(observed, seed, mode, step, tonic):
    if mode == "uniform":
        rng = policy.Random(seed ^ 0x6E34BA18)
        return observed["proposal"] is None and observed["action"] == [rng.choice(policy.ACTIONS)
                                                                       for _ in range(step)][-1]

    def response(command, **kwargs):
        require(command == "propose" and kwargs == {"tonic": tonic}, "wrong proposal request")
        return observed["proposal"]
    groups = groups_for(seed)
    result, index = policy.MotorChannels(response, mode, groups).propose(tonic, step)
    require(result["spikes"] == sorted(result["spikes"]) and all(
        0 <= t <= 64000 and 0 <= p < 32 for t, p in result["spikes"]), "wrong native spike range")
    return observed["action"] == ("wait" if index is None else policy.ACTIONS[index])


def groups_for(seed):
    return policy.native_policy(lambda kind, **kwargs: None, seed, "local")[1].groups


def audit(session, fixture, labels):
    seed = session["seed"]
    start, tonic, edges = fixture
    records = session["records"]
    failed = records[-1]["kind"] == "failure"
    reason = records[-1]["reason"] if failed else ""
    actual = records[:-1] if failed else records
    expected = list(schedule(seed))
    require(len(actual) <= len(expected) and (failed or len(expected) == len(actual)), "truncated guest")
    previous, first = start, None
    errors = controls = physical = 0
    trials, runs = [], []
    for i, stage in enumerate(expected):
        kind = stage["kind"]
        row = actual[i] if i < len(actual) else None
        if row:
            require(all(row[k] == v for k, v in stage.items()), "sequence changed")
        if kind == "start" and row:
            errors += int(row["cold"] != start)
        elif kind == "arm":
            mode = stage["mode"]
            seen, links = set(), set()
            local = []
        elif kind in ("prepare", "idle") and row:
            controls += 1
            target, _ = transition(edges, previous, row["action"])
            errors += int(not verify_hardware(row) or row["before"] != previous
                          or row["after"] != target or (kind == "idle" and target != start))
            previous = target
        elif kind == "init" and row:
            expected_graph = None if mode == "uniform" else {
                "cells": 43913, "contacts": 155552, "frame_us": 94000, "op": "init", "quorum": 6,
            }
            require(row["graph"] == expected_graph, "graph changed")
            require(row["groups"] == (None if mode == "uniform" else groups_for(seed)),
                    "wrong motor binding")
            if previous == start:
                seen.add(start)
        elif kind == "decision":
            decision = row
            step = stage["step"]
            if row:
                if mode != "uniform" and step == 1:
                    if first is None:
                        first = row["proposal"]
                    require(first == row["proposal"], "different initial native response")
                require(proposal_check(row, seed, mode, step, row["tonic"]), "wrong native actuator")
        elif kind == "physical":
            measured = row
            physical += int(row is not None)
        elif kind == "response":
            valid = visible = novel = False
            target = None
            if row:
                action = decision["action"]
                target, pulses = transition(edges, previous, action)
                valid = (verify_hardware(measured) and action == measured["action"]
                         and measured["before"] == previous and measured["after"] == target
                         and decision["tonic"] == tonic[previous] and row["pulse"] == pulses
                         and (row["pixels"] > 0) == (target != previous))
                if mode == "uniform":
                    require(row["receipt"] is None, "control unexpectedly has a neural receipt")
                elif valid:
                    received = row["receipt"]
                    channel = policy.MotorChannels(lambda *a, **k: received, mode, groups_for(seed))
                    channel.feedback(run.deliver(measured), pulses, step)
                if valid:
                    visible, novel = target != previous, target not in seen
                    seen.add(target)
                    if visible:
                        links.add((previous, target))
            errors += int(decision is not None and not valid)
            neuron = (decision or {}).get("proposal") or {}
            feedback = (row or {}).get("receipt") or {}
            record = {
                "seed": seed, "mode": mode, "step": step,
                "action": measured["action"] if measured else "missing",
                "state": "/".join(labels[previous]) if valid else "",
                "target": "/".join(labels[target]) if valid else "",
                "valid": int(valid), "visible": int(visible), "novel": int(novel),
                "features": neuron.get("feature_count", 0), "spikes": len(neuron.get("spikes", [])),
                "changes": neuron.get("changes", 0), "brakes": sum(neuron.get("brakes", [])),
                "observations": len(feedback.get("observations", [])),
            }
            local.append(record)
            trials.append(record)
            if target:
                previous = target
            if step == run.design(seed)[1]:
                pages = [labels[h] for h in seen if len(labels[h]) == 3]
                counts = Counter({k: sum(r[k] for r in local) for k in (
                    "valid", "visible", "novel", "changes", "spikes", "brakes", "observations")})
                waits = sum(r["valid"] and r["action"] == "wait" for r in local)
                runs.append({
                    "seed": seed, "mode": mode, "n": len(local), **counts,
                    "waits": waits, "ineffective": counts["valid"] - counts["visible"] - waits,
                    "unique": len(seen), "edges": len(links), "pages": len(pages),
                    "documents": len({tuple(p[:2]) for p in pages}),
                    "revisits": counts["visible"] - counts["novel"],
                })
    return trials, runs, {"seed": seed, "complete": not failed, "failure": reason, "errors": errors,
                          "controls": controls, "physical": physical}


def decision(runs, reports):
    def total(arm):
        paths = [r for r in runs if r["mode"] == arm]
        return {"mode": arm, **{k: sum(r[k] for r in paths) for k in paths[0] if k not in ("seed", "mode")}}

    totals = {m: total(m) for m in policy.MODES}
    coverage = {(r["seed"], r["mode"]): r["unique"] for r in runs}
    deltas = {m: [coverage[s, "local"] - coverage[s, m] for s in run.SEEDS]
              for m in ("frozen", "uniform")}
    central = {m: median(d) for m, d in deltas.items()}
    paired = sum(min(a, b) > 0 for a, b in zip(*deltas.values(), strict=True))
    learned = totals["local"]
    physical = (all(s["complete"] and not s["errors"] for s in reports)
                and all(r["valid"] == r["n"] == 256 for r in totals.values()))
    exploration = (physical and min(central.values()) >= 2 and paired >= 3 and learned["waits"] <= 32
                   and all(learned["visible"] > totals[m]["visible"] for m in policy.MODES[1:])
                   and all(learned["documents"] >= totals[m]["documents"] for m in deltas))
    return list(totals.values()), {
        "physical_and_fixture": physical, "paired_wins": paired, "median_diversity_delta": central,
        "diversity_deltas": deltas, "exploration": exploration,
    }


def route_diagnosis(session, transitions):
    """Exploratory: compare brake emissions to physically reachable transitions."""
    totals = {}
    for record in session["records"]:
        kind = record["kind"]
        if kind == "arm":
            mode = record["mode"]
            if mode != "uniform":
                totals[mode] = Counter()
        if kind == "decision":
            proposal = record["proposal"]
        if kind == "physical":
            before, after = record["before"], record["after"]
        if kind == "response" and proposal is not None:
            available = {i for i, key in enumerate(policy.ACTIONS) if transitions[before, key][0] != before}
            brakes = {i for i, count in enumerate(proposal["brakes"]) if count}
            observed = bool(record["receipt"]["observations"])
            totals[mode].update(slots=1, useful=len(available), ineffective=4-len(available),
                                useful_braked=len(available & brakes),
                                ineffective_braked=len(brakes - available),
                                all_useful_braked=int(available <= brakes),
                                observed_visible=int(observed and before != after),
                                observed_static=int(observed and before == after))
    return [{"seed": session["seed"], "mode": name, **stats} for name, stats in totals.items()]


def summarize(data):
    sources(data)
    calibrated = runner.load(run.PILOT)
    calibration(calibrated)
    fixture = policy.load_fixture()
    with policy.STATE_TABLE.open(newline="") as file:
        labels = {row["screen"]: row["state"].split("/") for row in DictReader(file)}
    require(tuple(s["seed"] for s in data["sessions"]) == run.SEEDS, "missing or repeated seeds")
    trials, runs, guests = [], [], []
    for session in data["sessions"]:
        observations, paths, report = audit(session, fixture, labels)
        trials.extend(observations)
        runs.extend(paths)
        guests.append(report)
    require(len(trials) == 1024 and len(runs) == 16, "planned denominator changed")
    totals, gate = decision(runs, guests)
    diagnosis = [row for s in data["sessions"] for row in route_diagnosis(s, fixture[2])]
    return {"trials.csv.gz": trials, "runs.csv": runs, "totals.csv": totals, "guests.csv": guests,
            "routes.csv": diagnosis}, gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    tables, gate = summarize(runner.load(run.ARCHIVE))
    if args.command == "write":
        for name, rows in tables.items():
            write(run.OUT / name, rows)
        runner.save(run.OUT / "gate.json", gate)
    else:
        with TemporaryDirectory() as work:
            for name, rows in tables.items():
                target = Path(work) / name
                write(target, rows)
                require(target.read_bytes() == (run.OUT / name).read_bytes(), "changed " + name)
            require(gate == runner.load(run.OUT / "gate.json"), "changed criteria")
    print(gate)


if __name__ == "__main__":
    main()
