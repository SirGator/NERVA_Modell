"""Causal use of earlier physical Blender effects in a shared native graph."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from pathlib import Path
from random import Random
from subprocess import check_output

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..prediction import study as capture

HERE = Path(__file__).resolve().parent
BINARY = capture.RESEARCH / "target/release/nerva-active-blender-history"
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SUMMARY = RESULTS / "summary.json"
SEEDS = (95431, 95432, 95433)
ARMS = ("chronological", "frozen", "time_permuted")
BLOCKS = 8
APPROACH = {"left": 1, "right": -1}
CONTROLS = ("cut_history", "missing_history", "no_prior_copy", "no_tone", "cut_current_copy")


def plan(table, seed, arm):
    order = Random(seed ^ 0x4FF0761C)
    binding = dict(zip(capture.KEYS, order.sample(range(len(capture.KEYS)), len(capture.KEYS)), strict=True))
    endpoints = []
    timeline = []
    for condition, source in [("translation", "authentic"), ("translation", "swapped"), ("rotation", "authentic")]:
        for index, scene in enumerate(capture.SCENES):
            prior_scene = capture.SCENES[1 - index] if source == "swapped" else scene
            for key in capture.KEYS:
                old = table[prior_scene, condition, APPROACH[key], key]
                now = table[scene, condition, 0, key]
                require(old["after_sha256"] == now["before_sha256"], "earlier motion did not reach identical center")
                motor = binding[key]
                timeline.append({
                    "tonic": now["tonic"], "prior": old["effect"], "prior_motor": motor,
                    "motor": motor, "effect": now["effect"], "onset": 25_000,
                })
                endpoints.append({
                    "scene": scene, "prior_scene": prior_scene, "condition": condition, "key": key,
                    "source": source, "motor": motor, "center_sha256": now["before_sha256"],
                    "previous_sha256": old["before_sha256"], "target_sha256": now["after_sha256"],
                })
    training = []
    for block in range(BLOCKS):
        onset = 25_000 if arm != "time_permuted" else (5_000 if block % 2 == 0 else 45_000)
        training.extend({**episode, "onset": onset} for episode in order.sample(timeline[:4], 4))
    return {"seed": seed, "learning": arm != "frozen", "training": training, "probes": timeline}, endpoints


def audit_inputs(table):
    witnessed = []
    for condition, key in product(capture.CONDITIONS, capture.KEYS):
        earlier = [table[scene, condition, APPROACH[key], key] for scene in capture.SCENES]
        later = [table[scene, condition, 0, key] for scene in capture.SCENES]
        require(later[0]["tonic"] == later[1]["tonic"], "current center does not physically collide")
        previous = [capture.addresses(row["effect"]) for row in earlier]
        subsequent = [capture.addresses(row["effect"]) for row in later]
        witnessed.append({
            "condition": condition, "key": key,
            "earlier_exclusive_carriers": [len(previous[i] - previous[1-i]) for i in range(2)],
            "later_exclusive_carriers": [len(subsequent[i] - subsequent[1-i]) for i in range(2)],
            "earlier_packet_equality": earlier[0]["effect"] == earlier[1]["effect"],
        })
    return witnessed


def measure(binary, stimulus_path):
    table = capture.load_capture(stimulus_path)
    files = (Path(__file__), HERE / "PLAN.md", HERE / "Cargo.toml", HERE / "Cargo.lock",
             Path(capture.__file__), *sorted((HERE / "src").glob("*.rs")))
    sources = {str(path.relative_to(capture.RESEARCH)): checksum(path) for path in files}
    build = {
        "binary": checksum(binary), "capture": checksum(stimulus_path),
        "model": check_output(["git", "rev-parse", "HEAD"], cwd=HERE, text=True).strip(),
        "core": check_output(["git", "rev-parse", "HEAD"], cwd=capture.RESEARCH.parents[1] / "NERVA", text=True).strip(),
    }

    def run(case):
        seed, arm = case
        job, endpoints = plan(table, seed, arm)
        native = capture.run_native(binary, job)
        return {"seed": seed, "arm": arm, "endpoints": endpoints, "job_hash": runner.digest(job), "native": native}

    with ThreadPoolExecutor(max_workers=3) as pool:
        histories = list(pool.map(run, product(SEEDS, ARMS)))
    require(build["capture"] == checksum(stimulus_path) and build["binary"] == checksum(binary),
            "physical capture or native binary changed")
    require(sources == {str(path.relative_to(capture.RESEARCH)): checksum(path) for path in files},
            "source changed during measurement")
    return {"build": build, "sources": sources, "input_audit": audit_inputs(table), "histories": histories}


def audit_probe(trace, episode, control="after"):
    require(not trace["sensory"] and not trace["changes"], "probe used future input or modified learning")
    require(all(time <= 24_999 for kind in ("output", "prediction") for time, _ in trace[kind]),
            "forecast followed physical output onset")
    port = episode["motor"]
    prior_motor = episode["prior_motor"]
    require(trace["motor"] == [[22_000, port]]
            and trace["copy"] == ([] if control == "cut_current_copy" else [[22_400, port]]),
            "unexpected current motor lineage")
    require(trace["prior_motor"] == ([] if control == "no_prior_copy" else [[2_000, prior_motor]])
            and trace["prior_copy"] == ([] if control == "no_prior_copy" else [[2_400, prior_motor]]),
            "unexpected previous motor lineage")
    require(bool(trace["tone"]) == (control != "no_tone"), "unexpected current tonic lineage")
    require(capture.addresses(trace["prior_sensory"]) == (
        set() if control == "missing_history" else capture.addresses(episode["prior"])
    ), "previous physical receptor dose changed")


def summarize_run(history, table):
    seed, arm = history["seed"], history["arm"]
    job, endpoints = plan(table, seed, arm)
    require(history["endpoints"] == endpoints and history["job_hash"] == runner.digest(job),
            "raw acquisition plan or labels differ")
    record = history["native"]
    probes = job["probes"]
    require(len(record["reference"]) == len(record["after"]) == len(probes), "missing native probe")
    target = [capture.addresses(trace["output"]) for trace in record["reference"]]
    require(all(support == capture.addresses(episode["effect"])
                for support, episode in zip(target, probes, strict=True)), "sensor reference lost actual carrier")
    require(all(target[:4]) and target[0] != target[2] and target[1] != target[3],
            "translation references are uninformative amid current-view collision")
    for episode, trace in zip(probes, record["after"], strict=True):
        audit_probe(trace, episode)
    for episode, trace in zip(probes[:4], record["before"], strict=True):
        audit_probe(trace, episode)
    control_spikes = {}
    for kind in CONTROLS:
        count = 0
        for trace, episode in zip(record[kind], probes[:4], strict=True):
            audit_probe(trace, episode, kind)
            count += len(trace["output"]) + len(trace["prediction"])
        control_spikes[kind] = count
    observed = [capture.addresses(trace["output"]) for trace in record["after"]]
    latched = all(capture.addresses(trace["latched"]) == capture.addresses(episode["prior"])
                  and all(time == 8_500 for time, _ in trace["latched"])
                  for episode, trace in zip(probes, record["after"], strict=True))
    switched = all(observed[i + 4] == observed[i ^ 2] for i in range(4))
    signed = [observed[i] == target[i] for i in range(4)]
    yaw_same = all(record["after"][i]["latched"] == record["after"][i + 2]["latched"]
                   and record["after"][i]["prediction"] == record["after"][i + 2]["prediction"]
                   and record["after"][i]["output"] == record["after"][i + 2]["output"] for i in (8, 9))
    before = [capture.addresses(trace["output"]) for trace in record["before"]]
    changes = sum(trace["changes"] for trace in record["acquisition"])
    require(len(record["acquisition"]) == 4 * BLOCKS and (arm != "frozen" or not changes),
            "incomplete acquisition or weight drift under freeze")
    dose = [sum(len(trace[kind]) for trace in record["acquisition"]) for kind in ("prior_sensory", "sensory")]
    return {
        "seed": seed, "arm": arm, "exact": sum(signed), "latched": latched,
        "switched": switched, "yaw_same": yaw_same, "control_spikes": control_spikes,
        "before": all(a == b for a, b in zip(before, target[:4], strict=True)),
        "passed": all(signed) and latched and switched and yaw_same and not any(control_spikes.values()),
        "target_sizes": [len(s) for s in target[:4]], "predicted_sizes": [len(s) for s in observed[:4]],
        "changes": changes, "dose": dose,
    }


def summarize(bundle, table):
    require(bundle["input_audit"] == audit_inputs(table), "physical history audit differs")
    rows = []
    budgets, doses = {}, {}
    for history in bundle["histories"]:
        record = history["native"]
        seed = history["seed"]
        budget = record["cells"], record["contacts"], record["graph"]
        require(budgets.setdefault(seed, budget) == budget, "conditions used unmatched tissue")
        row = summarize_run(history, table)
        require(doses.setdefault(seed, row["dose"]) == row["dose"], "controls changed exposure dose")
        rows.append(row)
    require(len(rows) == len(SEEDS) * len(ARMS)
            and {(row["seed"], row["arm"]) for row in rows} == set(product(SEEDS, ARMS)),
            "incomplete or duplicated comparisons")
    totals = {arm: {label: sum(row[label] for row in rows if row["arm"] == arm)
                    for label in ("exact", "before", "passed")} for arm in ARMS}
    success = totals["chronological"]["passed"]
    gate = success >= 2 and all(success >= totals[arm]["passed"] + 2 for arm in ARMS[1:])
    gate &= all(totals[arm]["before"] <= 1 for arm in ARMS)
    return {"passed": gate, "totals": totals, "budget": list(next(iter(budgets.values())))[:2],
            "input_audit": bundle["input_audit"], "runs": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("audit", "record", "verify", "replay"))
    parser.add_argument("--capture", default=capture.CAPTURE, type=Path)
    parser.add_argument("--binary", default=BINARY, type=Path)
    options = parser.parse_args()
    stimulus_path = options.capture.resolve()
    table = capture.load_capture(stimulus_path)
    if options.op == "audit":
        print(json.dumps(audit_inputs(table), indent=2))
        return
    if options.op == "record":
        require(not ARCHIVE.exists() and not SUMMARY.exists(), "preserve predeclared history measurement")
        bundle = measure(options.binary.resolve(), stimulus_path)
        report = summarize(bundle, table)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, bundle)
        runner.save(SUMMARY, report)
    else:
        bundle = runner.load(ARCHIVE)
        require(bundle["build"]["capture"] == checksum(stimulus_path), "different Blender captures")
        report = summarize(bundle, table)
        require(report == runner.load(SUMMARY), "archived report differs")
        if options.op == "replay":
            rerun = measure(options.binary.resolve(), stimulus_path)
            require(rerun["sources"] == bundle["sources"] and rerun["histories"] == bundle["histories"],
                    "native history replay differed")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
