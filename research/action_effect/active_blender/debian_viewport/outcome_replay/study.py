"""Continuous native choices on the complete graph of measured Blender camera edges."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from pathlib import Path
from random import Random

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import corpus
from ..native_choice import capture as physical
from ...debian_choice import live


SEEDS = range(95711, 95717)
ARMS = ("intact", "cut", "frozen", "blind", "uniform")
FREE = 48
ARCHIVE = corpus.HERE / "results" / "policy.json.gz"


class Scene:
    def __init__(self, dataset):
        self.family = dataset["family"]
        self.tonic = dataset["coarse"]
        self.edges = {}
        for edge in dataset["edges"]:
            self.edges.setdefault((edge["pose"], edge["key"]), []).append(edge)

    def start(self):
        return self.edges[0, "left"][0]["before"]

    def transition(self, pose, view, key):
        if key == "wait":
            return {"pose": pose, "key": key, "target": pose, "before": view, "after": view,
                    "tonic": self.tonic[view], "pulse": []}
        candidates = self.edges[pose, key]
        after = next((candidate for candidate in candidates if candidate["before"] == view), candidates[0])
        require(after["tonic"] == self.tonic[view], "incompatible physical source for the continuation")
        return after


def begin(request, seed, arm):
    initial = live.initial(seed, "frozen" if arm == "frozen" else "gated")
    response = request(initial | {"outcome": "intact" if arm == "frozen" else arm})
    require(response == {"op": "init", "cells": 6550, "contacts": 604834, "ports": 2,
                         "read_us": 43000, "frame_us": 64000}, "different matched graph")


def warm(request, seed, scene, arm):
    pose, view, prior = 0, scene.start(), None
    actions = live.KEYS if seed % 2 else tuple(reversed(live.KEYS))
    for step in range(1, live.WARM + 1):
        key = actions[(step - 1) % 2]
        edge = scene.transition(pose, view, key)
        require(edge["target"] != pose, "practice movement hit the camera limit")
        if request:
            payload = live.sensory_request(step, key, edge["tonic"], edge["pulse"])
            prior = request(payload)
            live.audit.verify_receipt(payload, prior, step, arm == "frozen")
        pose, view = edge["target"], edge["after"]
    require(pose == 0, "noncentral practice endpoint")
    return prior


def behavior(binary, pilot, scene, seed, arm):
    previous = None
    observations = []
    random = Random(seed ^ 0xD17E)
    with (nullcontext() if arm == "uniform" else live.engine.host(binary)) as request:
        if request:
            begin(request, seed, arm)
        previous = warm(request, seed, pilot, arm)
        pose, view = 0, scene.start()
        for step in range(live.WARM + 1, live.WARM + FREE + 1):
            tonic = scene.tonic[view]
            proposal = request({"op": "propose", "tonic": tonic}) if request else None
            key = live.chosen(proposal, previous, step) if request else random.choice(live.KEYS)
            edge = scene.transition(pose, view, key)
            record = {"step": step, "key": key, "pose": pose, "target": edge["target"],
                      "before": view, "sample_before": edge["before"], "after": edge["after"]}
            if request:
                payload = live.sensory_request(step, key, tonic, edge["pulse"])
                previous = request(payload)
                live.audit.verify_receipt(payload, previous, step, arm == "frozen")
                record |= {"quorum_us": proposal["quorum_us"], "outcome": proposal["outcome"],
                           "weights": previous["outcome_weights"], "plastic_changes": previous["changes"],
                           "proposal_hash": runner.digest(proposal), "receipt_hash": runner.digest(previous)}
            observations.append(record)
            pose, view = edge["target"], edge["after"]
    return {"family": scene.family, "seed": seed, "arm": arm, "trials": observations}


def probe(binary, pilot, seed, port, moved):
    key = live.KEYS[port]
    edge = pilot.edges[(-1, 1)[port] if moved else (-2, 2)[port], key][0]
    with live.engine.host(binary) as request:
        begin(request, seed, "intact")
        warm(request, seed, pilot, "intact")
        experience = live.sensory_request(live.WARM, key, edge["tonic"], edge["pulse"])
        feedback = request(experience)
        current = pilot.tonic[edge["after"]]
        normal = request({"op": "probe", "tonic": current})
        cut = request({"op": "probe", "tonic": current, "cut_outcome": True})
        require(all(normal[k] == cut[k] for k in ("prepared_us", "forecast", "ready_us", "trace_copy",
                                                "trace_latches", "outcome")), "fork changed upstream evidence")
        return {"seed": seed, "port": port, "moved": moved, "physical": edge, "feedback": feedback,
                "active": normal, "cut": cut}


def summarize(series, probes):
    def own_outcome(row):
        port = row["port"]
        active, cut = row["active"], row["cut"]
        braking = [p for _, p in active["outcome"]["brake"]]
        weight = row["feedback"]["outcome_weights"][port]
        if row["moved"]:
            return weight < 1 and not braking and active["quorum_us"] == cut["quorum_us"]
        return (weight > 1 and braking == [port] and active["quorum_us"][port] is None
                and cut["quorum_us"][port] is not None
                and active["quorum_us"][1 - port] == cut["quorum_us"][1 - port])

    pair_gates = {seed: all(own_outcome(p) for p in probes if p["seed"] == seed) for seed in SEEDS}
    scores = {}
    for lap in series:
        name, seed, arm, trials = (lap[k] for k in ("family", "seed", "arm", "trials"))
        moved = {(r["pose"], r["target"]) for r in trials if r["pose"] != r["target"]}
        blocked = lambda row: row["pose"] == row["target"] and row["key"] != "wait"
        trained_side = -1 if seed % 2 else 1
        trained_edges = {(0, trained_side), (trained_side, 0)} if name == "pilot" else set()
        scores.setdefault(name, {}).setdefault(seed, {})[arm] = {
            "moves": sum(r["pose"] != r["target"] for r in trials), "blocked": sum(map(blocked, trials)),
            "repeat_blocked": sum(blocked(a) and blocked(b) and a["key"] == b["key"]
                                  for a, b in zip(trials, trials[1:])),
            "new_edges": len(moved - trained_edges), "views": len({0, *(r["target"] for r in trials)}),
            "waits": sum(r["key"] == "wait" for r in trials),
        }
    gates = {name: {"short_adjustment": sum(s["intact"]["repeat_blocked"] < s["cut"]["repeat_blocked"]
                                          for s in runs.values()),
                    "exploration": sum(all(s["intact"]["moves"] >= s[arm]["moves"]
                                           and s["intact"]["new_edges"] > s[arm]["new_edges"]
                                           for arm in ("frozen", "uniform")) for s in runs.values())}
             for name, runs in scores.items()}
    return {"causal": sum(pair_gates.values()), "causal_by_seed": pair_gates,
            "scores": scores, "gates_passing_starts": gates}


def execute(binary, datasets, workers):
    scenes = [Scene(data) for data in datasets]
    pilot = scenes[0]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        cases = [pool.submit(probe, binary, pilot, seed, port, moved)
                 for seed in SEEDS for port in range(2) for moved in (False, True)]
        runs = [pool.submit(behavior, binary, pilot, scene, seed, arm)
                for scene in scenes for seed in SEEDS for arm in ARMS]
        probes = [case.result() for case in cases]
        print("causal probes complete", flush=True)
        laps = [run.result() for run in runs]
    return {"binary": fingerprint(binary), "sources": {d["family"]: d["source"] for d in datasets},
            "probes": probes, "laps": laps, "summary": summarize(laps, probes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify", "public"))
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--transfer", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=4)
    args = parser.parse_args()
    if args.command == "record":
        require(not ARCHIVE.exists() and args.binary and args.transfer, "record a fresh complete comparison")
    if args.command == "verify":
        require(args.binary and args.transfer, "full replay requires the native binary and transfer corpus")
    if args.command != "public":
        datasets = [runner.load(corpus.RESULT), *corpus.transfer(args.transfer)]
        response = execute(args.binary, datasets, args.workers)
        if args.command == "record":
            runner.save(ARCHIVE, response)
        require(runner.encode(runner.load(ARCHIVE)) == runner.encode(response), "changed local replay")
    bundle = runner.load(ARCHIVE)
    result = summarize(bundle["laps"], bundle["probes"])
    require(runner.encode(result) == runner.encode(bundle["summary"]), "changed public evaluation")
    print(result["gates_passing_starts"], "causal", result["causal"])


if __name__ == "__main__":
    main()
