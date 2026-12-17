#!/usr/bin/env python3
"""Fork archived physical motor states and permute the existing 0→prep delays."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import gzip
import hashlib
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ARCHIVE = "982f9c96de0dbd3c97a055be024ba48a18841bd3405058fb5f1026e0ba0c4c0a"
PERMUTATIONS = tuple(permutations(range(4)))
DELAYS = (15000, 15080, 15160, 15240)
PORTS = ("left", "right", "down", "up")
ARMS = ("intact", "cut", "frozen")
LEAD = 50
FALLBACK = 20_000


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def host(binary):
    with subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as process:
        def send(request):
            process.stdin.write(json.dumps(request, separators=(",", ":")) + "\n")
            process.stdin.flush()
            received = process.stdout.readline()
            if not received:
                raise RuntimeError(f"native host stopped: {process.returncode}")
            response = json.loads(received)
            if response["op"] == "error":
                raise RuntimeError(response["message"])
            return response

        try:
            yield send
        finally:
            process.stdin.close()


def canon(proposal):
    return {k: v for k, v in proposal.items() if k not in ("op", "preparation_delays_us")}


def direction(proposal, key):
    expected = PORTS.index(key) if key in PORTS else "wait"
    assert proposal["action"] == expected
    return expected


def support(traces):
    return [sorted({address for _, address in port}) for port in traces]


def relative(traces, prepared):
    return [
        [(time - origin, address) for time, address in port]
        if origin is not None else []
        for port, origin in zip(traces, prepared, strict=True)
    ]


def relative_sites(times, prepared):
    return [time - origin if time is not None and origin is not None else None
            for time, origin in zip(times, prepared, strict=True)]


def choice(times):
    candidates = sorted((t, i) for i, t in enumerate(times) if t is not None)
    if not candidates or (len(candidates) > 1 and candidates[1][0] - candidates[0][0] < LEAD):
        return "wait"
    return candidates[0][1]


def witnesses(output, same):
    offsets = relative_sites(same["quorum_us"], same["prepared_us"])
    port_delays = output["preparation_delays_us"]
    fixed = [None if offset is None else delay + 1 + offset for delay, offset in zip(port_delays, offsets)]
    forecast = output["forecast"]
    archived = same["forecast"]
    times = sorted(t for t in output["quorum_us"] if t is not None)
    return {
        "winner_changed": output["action"] != same["action"],
        "forecast_exact": forecast == archived,
        "forecast_absolute_support": support(forecast) == support(archived),
        "forecast_relative": relative(forecast, output["prepared_us"]) == relative(archived, same["prepared_us"]),
        "ready_exact": output["ready_us"] == same["ready_us"],
        "ready_relative": relative_sites(output["ready_us"], output["prepared_us"])
            == relative_sites(same["ready_us"], same["prepared_us"]),
        "ready_presence": [t is not None for t in output["ready_us"]] == [t is not None for t in same["ready_us"]],
        "matches_exact": output["matches"] == same["matches"],
        "matches_support": support(output["matches"]) == support(same["matches"]),
        "opponent_exact": output["opponent_us"] == same["opponent_us"],
        "opponent_presence": [t is not None for t in output["opponent_us"]] == [t is not None for t in same["opponent_us"]],
        "outcome_exact": output["outcome"] == same["outcome"],
        "predecessor_exact": output["trace_latches"] == same["trace_latches"] and output["trace_copy"] == same["trace_copy"],
        "first_prepared": output["action"] == port_delays.index(DELAYS[0]),
        "identity_eligible_rank": output["action"] == choice(fixed),
        "lead_us": times[1] - times[0] if len(times) > 1 else None,
        "early_quorum": [offset is not None and offset < FALLBACK
                        for offset in relative_sites(output["quorum_us"], output["prepared_us"])],
        "fallback_quorum": [offset is not None and offset >= FALLBACK
                           for offset in relative_sites(output["quorum_us"], output["prepared_us"])],
    }


def validate_probe(output, order, archived):
    times = [DELAYS[r] for r in order]
    assert output["op"] == "probe" and output["opportunity"] == archived["opportunity"]
    assert output["changes"] == 0 and output["preparation_delays_us"] == times
    assert output["prepared_us"] == [t + 1 for t in times]
    assert output["outcome"]["weights"] == archived["outcome"]["weights"]
    assert output["action"] == choice(output["quorum_us"])
    return witnesses(output, archived)


def run_arm(data, session, binary):
    arm = session["arm"]
    assert session["seed"] == 95741 and session["error"] is None
    assert session["readonly"] == [True, True] and len(session["rows"]) == 32
    with host(binary) as send:
        confirm = send({
            "op": "init", "seed": session["seed"], "ports": 4,
            "early_vote_requires_forecast": True, "relay": True,
            "learning": arm != "frozen", "outcome": arm if arm == "cut" else "intact",
        })
        assert confirm == session["init"] == {
            "op": "init", "cells": 11178, "contacts": 1208516, "ports": 4,
            "read_us": 43000, "frame_us": 64000,
        }
        for training, recorded in zip(data["samples"] * 2, session["practice"], strict=True):
            assert send(training) == recorded
        completed = []
        for index, row in enumerate(session["rows"], 1):
            archived = row["proposal"]
            assert archived["opportunity"] == row["step"] == index + 16
            key = row["key"]
            motor = direction(archived, key)
            assert row["reports"] == ([] if key == "wait" else [[key], []])
            order_at_archive = tuple(DELAYS.index(time - 1) for time in archived["prepared_us"])
            probe = {"op": "probe", "tonic": row["tonic"]}
            interventions = []
            for order in PERMUTATIONS:
                output = send({**probe, "preparation_order": order})
                checks = validate_probe(output, order, archived)
                if order == order_at_archive:
                    assert canon(output) == canon(archived)
                interventions.append({"output": output, "witnesses": checks})
            cut = None
            if arm == "intact":
                output = send({**probe, "preparation_order": order_at_archive, "cut_outcome": True})
                checks = validate_probe(output, order_at_archive, archived)
                cut = {"output": output, "witnesses": checks}
            assert send({"op": "propose", "tonic": row["tonic"]}) == archived
            assert send({"op": "feedback", "motor": motor, "pulses": row["pulse"]}) == row["receipt"]
            completed.append({"step": row["step"], "base": archived,
                              "preparation_order": order_at_archive, "rows": interventions, "cut": cut})
            if index % 8 == 0:
                print(f"{arm}: reproduced {index}/32 physical states and {index*24} timing forks.",
                      file=sys.stderr, flush=True)
    return completed


def summarize(records):
    total = Counter()
    wins = Counter()
    ranks = {port: Counter() for port in PORTS}
    support_states = 0
    horizontal_states = 0
    reachable = Counter()
    per_state = []
    for state in records:
        local = Counter()
        reach = False
        conserved = False
        for row in state["rows"]:
            output = row["output"]
            win = output["action"]
            local[win] += 1
            if isinstance(win, int):
                ranks[PORTS[win]][str(DELAYS.index(output["preparation_delays_us"][win]))] += 1
            if win in (0, 1):
                reach = True
                w = row["witnesses"]
                conserved |= all(w[k] for k in ("forecast_absolute_support", "ready_presence",
                                                "outcome_exact", "predecessor_exact"))
            for k, value in row["witnesses"].items():
                if isinstance(value, bool):
                    total[k] += value
            total["early_quorum"] += sum(row["witnesses"]["early_quorum"])
            total["fallback_quorum"] += sum(row["witnesses"]["fallback_quorum"])
        for i in local:
            reachable[i] += 1
        horizontal_states += reach
        support_states += conserved
        wins.update(local)
        per_state.append({str(k): v for k, v in local.items()})
    return {
        "counts": dict(total),
        "wins": {str(k): v for k, v in wins.items()},
        "ranks": {k: dict(v) for k, v in ranks.items()},
        "horizontal_states": horizontal_states,
        "conserved_horizontal_states": support_states,
        "reachable_states": {str(k): v for k, v in reachable.items()},
        "per_state": per_state,
        "matched_cut_changes": sum(bool(r["cut"] and r["cut"]["witnesses"]["winner_changed"]) for r in records),
    }


def run(args):
    if digest(args.dataset) != ARCHIVE:
        raise ValueError("unexpected published physical archive")
    with gzip.open(args.dataset, "rt") as source:
        data = json.load(source)
    sessions = {s["arm"]: s for s in data["sessions"]}
    assert set(sessions) == {*ARMS, "uniform"}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = {k: pool.submit(run_arm, data, sessions[k], args.binary) for k in ARMS}
        records = {k: job.result() for k, job in jobs.items()}
    summary = {k: summarize(data) for k, data in records.items()}
    return {
        "physical_source": "f57dd9a2f4dbd8ccaa49d850cf0d9228f0b0e6ff",
        "core": "6080dca17177925178b4e64656757a212420207e",
        "host_base": "22ce66c8746cb76a096de151c49dd7a8e4949448",
        "sha256_dataset": digest(args.dataset),
        "sha256_binary": digest(args.binary),
        "sources": {name: digest(HERE / name) for name in (
            "PLAN.md", "study.py", "../src/main.rs", "../src/graph.rs", "../src/outcome.rs")},
        "permutations": PERMUTATIONS,
        "summary": summary,
        "timing_control_passed": summary["intact"]["horizontal_states"] >= 24,
        "fixed_support_passed": summary["intact"]["conserved_horizontal_states"] >= 24,
        "observations": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--binary", type=Path, default=HERE / "../target/release/nerva-affordance-opponent")
    parser.add_argument("--output", type=Path, default=HERE / "results/permutations.json.gz")
    parser.add_argument("--workers", type=int, choices=range(1, 4), default=3)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.verify:
        parser.error("output already exists, use --verify or choose a new --output")
    results = run(args)
    payload = (json.dumps(results, separators=(",", ":"), sort_keys=True) + "\n").encode()
    if args.verify:
        with gzip.open(args.output, "rt") as source:
            original = json.load(source)
        if results.pop("sha256_binary") != original.pop("sha256_binary"):
            print("Executable checksum differs for this rebuild.", file=sys.stderr)
        assert original == json.loads(json.dumps(results)), "exact study mismatch"
        print("Exact physical history and preparation permutations verified.")
    else:
        with args.output.open("xb") as target:
            target.write(gzip.compress(payload, mtime=0))


if __name__ == "__main__":
    main()
