#!/usr/bin/env python3
"""Verify and summarize paired GUI stability runs, optionally split by seed."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import tomllib

from analysis.homeostasis_confirmation import endpoint
from contingency_eligibility_analysis import source_record
from evolution.spec import require


def summarize(spec, root):
    experiment = spec["experiment"]
    seeds = experiment["seeds"]
    arms = experiment["interventions"]
    doses = spec["parameters"][0]["values"]
    require(len(seeds) == len(set(seeds)) and len(arms) == len(set(arms))
            and len(doses) == len(set(doses)) and len(spec["parameters"]) == 1
            and spec["parameters"][0]["name"] == "train_episodes"
            and experiment["scenario"] == "gui_navigation" and experiment["verify_replay"]
            and {"core_only", "core_sensor"} <= set(arms) and 256 in doses,
            "expected the GUI stability study")
    runs = [root] if (root / "manifest.json").exists() else [root / str(s) for s in seeds]
    samples, inputs, builds = {}, {}, set()
    for path in runs:
        manifest = json.loads((path / "manifest.json").read_text())
        builds.add(manifest["engine_build_fnv1a64"])
        expected_seeds = seeds if path == root else [int(path.name)]
        expected = dict(spec, experiment=dict(experiment, seeds=expected_seeds))
        require(manifest["spec"] == expected, f"unexpected experiment in {path}")
        for job in manifest["jobs"]:
            record, _ = source_record((path / "records" / (job["id"] + ".json")).read_bytes())
            details = record["details"]
            require(record["job"] == job and record["full_replay_checked"]
                    and details["parameters_preserved"], "unverified trial")
            seed, arm, dose = job["seed"], job["intervention"], job["parameters"]["train_episodes"]
            key = seed, arm, dose
            require(seed in expected_seeds and key not in samples, "duplicate or misplaced trial")
            cfg = job["effective_config"]
            circuit = cfg["circuit"]
            require((cfg["seed"], cfg["arm"], cfg["train_episodes"]) == key
                    and cfg["probe_budget"] == 12 and cfg["frozen_probes"]
                    and cfg["probes_start_distance"] == [[3, 2], [2, 1], [4, 1], [3, 1]]
                    and all(circuit[k] == v for k, v in spec["base"].items())
                    and circuit["projection"] == "local", "unexpected probe configuration")
            if arm in ("core_only", "core_sensor"):
                require(circuit["scope"] == ("core" if arm == "core_only" else "core_sensor")
                        and all(circuit[k] for k in ("learning", "homeostasis", "development")),
                        "sensor contrast changes other learning rules")
            totals = Counter()
            first = []
            positions = [(x, goal) for x, d in cfg["probes_start_distance"] for goal in (x-d, x+d)]
            for probe, (x, goal) in zip(details["probes"], positions, strict=True):
                require((probe["start"], probe["target"]) == (x, goal), "unexpected probe")
                signals = probe["first_window"]
                signature = signals["input_fingerprint"], signals["generated"]
                require(inputs.setdefault((seed, dose, x, goal), signature) == signature,
                        "unmatched first-window input")
                for field in ("generated", "visual", "core", "motor"):
                    totals[field] += signals[field]
                keys = probe["keys"]
                require(0 < len(keys) <= cfg["probe_budget"], "invalid action count")
                first.append(keys[0] == ("a" if goal < x else "d"))
                totals["first_idle"] += keys[0] is None
                for action in keys:
                    require(x != goal, "extra key after reaching goal")
                    x = min(6, max(0, x + {"a": -1, "d": 1, None: 0}[action]))
                require((x == goal) == probe["success"] and
                        (x == goal or len(keys) == cfg["probe_budget"]), "invalid trajectory")
                totals["successes"] += x == goal
            totals["first_correct"] = sum(first)
            totals["both_correct"] = sum(a and b for a, b in zip(first[::2], first[1::2]))
            for name in ("successes", "first_idle", "first_correct", "both_correct"):
                require(totals[name] == record["metrics"][name], "inconsistent navigation counts")
            totals["negative_visual_currents"] = details["negative_visual_currents"]
            samples[key] = totals
    require(len(builds) == 1 and set(samples) == set(product(seeds, arms, doses)),
            "incomplete sweep or mismatched builds")
    rows = []
    for dose, arm in product(doses, arms):
        counts = Counter()
        for seed in seeds:
            counts.update(samples[seed, arm, dose])
        rows.append(dict(training=dose, arm=arm, **counts))
    # Treat a seed as the paired observation. The eight tasks share a checkpoint.
    differences = [samples[s, "core_only", 256]["visual"] - samples[s, "core_sensor", 256]["visual"]
                   for s in seeds]
    return dict(build=builds.pop(), seeds=seeds, trials=len(samples), rows=rows,
                visual_difference_at_256=endpoint(differences, True, 0.05, 614000))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(tomllib.loads(args.config.read_text()), args.results), indent=2))
