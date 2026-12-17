"""Causal native signed-effect prediction on physical Blender transition captures."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from pathlib import Path
from random import Random
import re
from subprocess import check_output, run

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parents[2]
CAPTURE = HERE.parent / "results/receptor_transitions.json"
BINARY = RESEARCH / "target/release/nerva-active-blender-prediction"
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SUMMARY = RESULTS / "summary.json"
FORECASTER = HERE.parent.parent / "affordance_prediction/src"
SCENES = ("baseline", "depth_swap")
CONDITIONS = ("translation", "rotation")
POSES = (-1, 0, 1)
KEYS = ("left", "right")
SEEDS = (95411, 95412, 95413)
ARMS = ("chronological", "frozen", "time_permuted")
BLOCKS = 8
CUTOFF = 24_999
CONTROLS = ("tone_only", "motor_only", "cut_copy")
FIELDS = ("scene", "condition", "pose", "key")


def addresses(spikes):
    return {address for _, address in spikes}


def pairs(pulses):
    return tuple(map(tuple, pulses))


def check_packets(pulses):
    require(isinstance(pulses, list) and len(pulses) <= 768, "invalid signed receptor packet list")
    require(all(
        isinstance(pulse, list) and len(pulse) == 2
        and type(pulse[0]) is int and 1 <= pulse[0] <= 3000
        and type(pulse[1]) is int and 0 <= pulse[1] < 384
        for pulse in pulses
    ), "out-of-range receptor packet")
    require(pulses == [list(pair) for pair in sorted(set(pairs(pulses)))], "duplicate or unordered receptor packets")


def stimulus_table(document):
    checked = {}
    for row in document["rows"]:
        key = tuple(row[name] for name in FIELDS)
        require(key not in checked and type(row["pose"]) is int, "duplicate or invalid capture index")
        for variable in ("tonic", "effect"):
            check_packets(row[variable])
        for frame in ("before_sha256", "after_sha256"):
            require(re.fullmatch(r"[0-9a-f]{64}", row[frame]) is not None, "invalid frame byte hash")
        checked[key] = row
    expected = set(product(SCENES, CONDITIONS, POSES, (*KEYS, "wait")))
    require(set(checked) == expected, "incomplete Blender presentation or physical actuation")
    for start in product(SCENES, CONDITIONS, POSES):
        previous = checked[(*start, "wait")]
        require(previous["before_sha256"] == previous["after_sha256"] and not previous["effect"],
                "the stationary no-op control changed")
        for key in KEYS:
            actuator = checked[(*start, key)]
            require(previous["before_sha256"] == actuator["before_sha256"]
                    and previous["tonic"] == actuator["tonic"], "different pre-action frames in matched moves")
    return checked


def load_capture(path):
    return stimulus_table(runner.load(path))


def block(scene, pose):
    if scene == "depth_swap":
        return "depth_swap"
    return "intermediate" if pose == 0 else "known"


def input_audit(table):
    rows = []
    for condition, pose in product(CONDITIONS, POSES):
        initial, changed = (table[(scene, condition, pose, "wait")] for scene in SCENES)
        for key in KEYS:
            a, b = (table[(scene, condition, pose, key)] for scene in SCENES)
            same_support = addresses(a["effect"]) == addresses(b["effect"])
            rows.append({
                "condition": condition, "pose": pose, "key": key,
                "same_before_hash": initial["before_sha256"] == changed["before_sha256"],
                "same_tonic": initial["tonic"] == changed["tonic"],
                "same_tonic_carriers": addresses(initial["tonic"]) == addresses(changed["tonic"]),
                "same_after_hash": a["after_sha256"] == b["after_sha256"],
                "same_effect": a["effect"] == b["effect"],
                "same_effect_carriers": same_support,
                "carrier_collision": initial["tonic"] == changed["tonic"] and not same_support,
            })
    return rows


def plan(table, condition, seed, arm):
    order = Random(seed ^ 0x87E57C3)
    binding = dict(zip(KEYS, order.sample(range(len(KEYS)), len(KEYS)), strict=True))
    endpoints = []
    references = []
    for scene, pose, key in product(SCENES, POSES, KEYS):
        row = table[(scene, condition, pose, key)]
        endpoints.append({
            "scene": scene, "pose": pose, "key": key, "motor": binding[key], "split": block(scene, pose),
            "before_sha256": row["before_sha256"], "after_sha256": row["after_sha256"],
        })
        references.append({"tonic": row["tonic"], "effect": row["effect"], "motor": binding[key], "onset": 25_000})
    known = [episode for episode, endpoint in zip(references, endpoints, strict=True) if endpoint["split"] == "known"]
    training = []
    for block_index in range(BLOCKS):
        onset = 25_000
        if arm == "time_permuted":
            onset = 5_000 if block_index % 2 == 0 else 45_000
        training.extend({**episode, "onset": onset} for episode in order.sample(known, len(known)))
    return {"seed": seed, "learning": arm != "frozen", "training": training, "probes": references}, endpoints


def run_native(binary, job):
    process = run([binary], input=json.dumps(job), capture_output=True, text=True, timeout=360)
    require(process.returncode == 0, f"native signed forecaster failed: {process.stderr}")
    return json.loads(process.stdout)


def measure(binary, capture):
    table = load_capture(capture)
    sources = (
        Path(__file__), HERE / "PLAN.md", HERE / "Cargo.toml", HERE / "Cargo.lock",
        HERE / "src/main.rs", FORECASTER / "main.rs", FORECASTER / "graph.rs",
    )
    manifest = {str(path.relative_to(RESEARCH)): checksum(path) for path in sources}
    artifact = {
        "binary": checksum(binary),
        "capture": checksum(capture),
        "model": check_output(["git", "rev-parse", "HEAD"], cwd=RESEARCH, text=True).strip(),
        "core": check_output(["git", "rev-parse", "HEAD"], cwd=RESEARCH.parents[1] / "NERVA", text=True).strip(),
    }

    def measure_one(case):
        condition, seed, arm = case
        job, endpoints = plan(table, condition, seed, arm)
        return {
            "condition": condition, "seed": seed, "arm": arm, "endpoints": endpoints,
            "job_hash": runner.digest(job), "native": run_native(binary, job),
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        histories = list(pool.map(measure_one, product(CONDITIONS, SEEDS, ARMS)))
    require(artifact["binary"] == checksum(binary) and artifact["capture"] == checksum(capture),
            "binary or Blender captures changed during measurement")
    require(manifest == {str(path.relative_to(RESEARCH)): checksum(path) for path in sources},
            "source changed during measurement")
    return {"build": artifact, "sources": manifest, "input_audit": input_audit(table), "histories": histories}


def jaccard(reference, observed):
    union = reference | observed
    return len(reference & observed) / len(union) if union else 0.0


def check_probe(trace, motor, *, tone, copy):
    require(not trace["sensory"] and trace["changes"] == 0, "prediction used actual feedback or changed learning")
    require(all(time <= CUTOFF for key in ("prediction", "output") for time, _ in trace[key]),
            "counted activity arrived after possible real feedback")
    require(bool(trace["tone"]) == tone, "tonic probe lineage failed")
    require(trace["motor"] == ([] if motor is None else [[22_000, motor]]), "motor mismatch")
    require(trace["copy"] == ([[22_400, motor]] if copy and motor is not None else []),
            "execution copy mismatch")


def summarize_run(history, table):
    condition, arm = history["condition"], history["arm"]
    native, endpoints = history["native"], history["endpoints"]
    expected = [(scene, pose, key) for scene, pose, key in product(SCENES, POSES, KEYS)]
    sequence = [(row["scene"], row["pose"], row["key"]) for row in endpoints]
    require(sequence == expected, "native record missed or reordered probe rows")
    references = [addresses(trace["output"]) for trace in native["reference"]]
    require(len(references) == len(endpoints), "missing native sensory reference")
    rows = []
    neutral = {kind: 0 for kind in CONTROLS}
    for i, endpoint in enumerate(endpoints):
        actual = table[(endpoint["scene"], condition, endpoint["pose"], endpoint["key"])]["effect"]
        support = references[i]
        isolated = True
        for kind in CONTROLS:
            trace = native[kind][i]
            check_probe(trace, None if kind == "tone_only" else endpoint["motor"],
                        tone=kind != "motor_only", copy=kind != "cut_copy")
            neutral[kind] += len(trace["output"])
            isolated &= not trace["output"] and not trace["prediction"]
        observed = {}
        for phase in ("before", "after"):
            trace = native[phase][i]
            check_probe(trace, endpoint["motor"], tone=True, copy=True)
            observed[phase] = addresses(trace["output"])
        rival = references[i ^ 1]
        match = jaccard(support, observed["after"])
        competitor = jaccard(rival, observed["after"])
        rows.append({
            **endpoint, "reference_matches_input": support == addresses(actual),
            "reference_size": len(support), "predicted_size": len(observed["after"]),
            "separable": bool(support and rival and support != rival),
            "strict_before": bool(support and observed["before"] == support),
            "strict_after": bool(support and observed["after"] == support),
            "jaccard": match, "alternative_jaccard": competitor,
            "controls_silent": isolated,
            "output_us": min((at for at, _ in native["after"][i]["output"]), default=None),
        })
    trained = [row for row in rows if row["split"] == "known"]
    intermediate = [row for row in rows if row["split"] == "intermediate"]
    def supported(row):
        return row["reference_matches_input"] and row["separable"] and row["controls_silent"]

    known_exact = all(supported(row) and row["strict_after"] for row in trained)
    held_match = all(supported(row) and row["jaccard"] >= 0.65
                     and row["jaccard"] >= row["alternative_jaccard"] + 0.10 for row in intermediate)
    require(len(native["training"]) == 4 * BLOCKS, "missing acquisition frame")
    changes = sum(trace["changes"] for trace in native["training"])
    require(arm != "frozen" or not changes, "frozen acquisition changed weights")
    dose = sum(len(trace["sensory"]) for trace in native["training"])
    sensors = {(row["scene"], row["pose"], row["key"]): table[
        (row["scene"], condition, row["pose"], row["key"])]["effect"] for row in trained}
    require(dose == BLOCKS * sum(len(pulses) for pulses in sensors.values()), "native acquisition lost sensory pulses")
    return {"rows": rows, "known_exact": known_exact, "held_usable": known_exact and held_match,
            "changes": changes, "dose": dose, "control_outputs": neutral}


def summarize(bundle, table):
    require(bundle["input_audit"] == input_audit(table), "Blender input audit differs")
    rows = []
    budgets = {}
    doses = {}
    for history in bundle["histories"]:
        condition, seed, arm = (history[field] for field in ("condition", "seed", "arm"))
        native = history["native"]
        budget = (native["cells"], native["contacts"], native["graph"])
        require(budgets.setdefault(seed, budget) == budget, "conditions used unmatched tissue")
        row = summarize_run(history, table)
        require(doses.setdefault((condition, seed), row["dose"]) == row["dose"], "controls changed exposure dose")
        rows.append({"condition": condition, "seed": seed, "arm": arm, **row})
    observed = {(row["condition"], row["seed"], row["arm"]) for row in rows}
    expected = set(product(CONDITIONS, SEEDS, ARMS))
    require(observed == expected and len(rows) == len(expected), "missing or duplicated matched conditions")
    results = {}
    for condition in CONDITIONS:
        totals = {}
        for arm in ARMS:
            selected = [row for row in rows if row["condition"] == condition and row["arm"] == arm]
            probes = {split: [p for row in selected for p in row["rows"] if p["split"] == split]
                      for split in ("known", "intermediate", "depth_swap")}
            totals[arm] = {
                "known_exact": sum(row["known_exact"] for row in selected),
                "held_usable": sum(row["held_usable"] for row in selected),
                "control_outputs": dict(sum((Counter(row["control_outputs"]) for row in selected), Counter())),
                "split_metrics": {
                    split: {
                        "probes": len(group),
                        "exact_after": sum(p["strict_after"] and p["reference_matches_input"]
                                           and p["controls_silent"] for p in group),
                        "exact_before": sum(p["strict_before"] for p in group),
                        "mean_jaccard": sum(p["jaccard"] for p in group) / len(group),
                        "missing_reference_carriers": sum(not p["reference_matches_input"] for p in group),
                    } for split, group in probes.items()
                },
            }
        active = totals["chronological"]
        passes = {
            metric: active[metric] >= 2 and active[metric] >= max(totals[arm][metric] for arm in ARMS[1:]) + 2
            for metric in ("known_exact", "held_usable")
        }
        results[condition] = {"arms": totals, "passes": passes}
    return {"conditions": results, "input_audit": bundle["input_audit"], "runs": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("audit", "record", "verify", "replay"))
    parser.add_argument("--capture", type=Path, default=CAPTURE)
    parser.add_argument("--binary", type=Path, default=BINARY)
    options = parser.parse_args()
    capture = options.capture.resolve()
    table = load_capture(capture)
    if options.op == "audit":
        print(json.dumps(input_audit(table), indent=2))
        return
    if options.op == "record":
        require(not ARCHIVE.exists() and not SUMMARY.exists(), "preserve first native measurements")
        bundle = measure(options.binary.resolve(), capture)
        summary = summarize(bundle, table)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, bundle)
        runner.save(SUMMARY, summary)
    else:
        bundle = runner.load(ARCHIVE)
        require(bundle["build"]["capture"] == checksum(capture), "different Blender capture")
        summary = summarize(bundle, table)
        require(summary == runner.load(SUMMARY), "archived measurement disagrees with raw traces")
        if options.op == "replay":
            rerun = measure(options.binary.resolve(), capture)
            require(rerun["sources"] == bundle["sources"] and rerun["histories"] == bundle["histories"],
                    "native acquisition or probe traces changed on replay")
    print(json.dumps(summary["conditions"], indent=2))


if __name__ == "__main__":
    main()
