"""Verify context-conditioned signed effect prediction in a native fork."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from csv import DictReader
from itertools import product
import json
from pathlib import Path
from random import Random
from subprocess import check_output, run

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_policy import study as room


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SUMMARY = RESULTS / "summary.json"
BINARY = HERE.parents[1] / "target/release/nerva-affordance-prediction"
PANELS = (("2", "3/1"), ("1/1", "2/1"))
KEYS = ("down", "ret")
SEEDS = (95121, 95122, 95123)
ARMS = ("chronological", "frozen", "time_permuted")
BLOCKS = 8
CUTOFF = 24_999
CONTROLS = ("tone_only", "motor_only", "cut_copy")


def signed_addresses(spikes):
    return {address for _, address in spikes}


def plan(case, tonic, transitions, screens):
    panel, seed, arm = case
    random = Random(seed ^ 0x37A680C2 ^ panel)
    motor_map = dict(zip(KEYS, random.sample(range(len(KEYS)), len(KEYS)), strict=True))
    probes = []
    endpoints = []
    for label, key in product(PANELS[panel], KEYS):
        state = screens[label]
        after, pulses = transitions[state, key]
        require(after != state and pulses, "crossed panel contains an ineffective action")
        probes.append({"tonic": tonic[state], "effect": pulses, "motor": motor_map[key], "onset": 25_000})
        endpoints.append({"initial": state, "physical_key": key, "successor": after,
                          "motor": motor_map[key], "pulses": len(pulses)})
    training = []
    for block in range(BLOCKS):
        onset = (5_000 if block % 2 == 0 else 45_000) if arm == "time_permuted" else 25_000
        training.extend({**episode, "onset": onset} for episode in random.sample(probes, len(probes)))
    return {
        "seed": seed,
        "learning": arm != "frozen",
        "training": training,
        "probes": probes,
    }, endpoints


def measure(binary):
    _, tonic, transitions = room.load_fixture()
    with room.STATE_TABLE.open(newline="") as source:
        screens = {row["state"]: row["screen"] for row in DictReader(source)}
    files = (room.CORPUS, room.STATE_TABLE, Path(room.__file__), Path(__file__), HERE / "PLAN.md",
             HERE / "Cargo.toml", HERE / "Cargo.lock", *sorted((HERE / "src").glob("*.rs")))
    sources = {str(path.relative_to(HERE.parents[1])): checksum(path) for path in files}
    build = {
        "binary": checksum(binary),
        "model": check_output(["git", "rev-parse", "HEAD"], cwd=HERE, text=True).strip(),
        "core": check_output(["git", "rev-parse", "HEAD"], cwd=HERE.parents[3] / "NERVA", text=True).strip(),
    }

    def measure_one(case):
        job, endpoints = plan(case, tonic, transitions, screens)
        result = run([binary], input=json.dumps(job), capture_output=True, text=True, timeout=360)
        require(result.returncode == 0, f"{case} native error: {result.stderr}")
        return {
            "panel": case[0], "seed": case[1], "arm": case[2], "endpoints": endpoints,
            "job_hash": runner.digest(job), "native": json.loads(result.stdout),
        }

    with ThreadPoolExecutor(max_workers=3) as pool:
        histories = list(pool.map(measure_one, product(range(len(PANELS)), SEEDS, ARMS)))
    require(sources == {str(path.relative_to(HERE.parents[1])): checksum(path) for path in files},
            "preregistered source changed during acquisition")
    require(build["binary"] == checksum(binary), "binary changed during acquisition")
    return {"build": build, "sources": sources, "histories": histories}


def audit_prediction(trace, motor, *, tone=True, copy=True):
    require(not trace["sensory"] and trace["changes"] == 0, "prediction used feedback or mutated weights")
    require(all(time <= CUTOFF for key in ("prediction", "output") for time, _ in trace[key]),
            "prediction timestamp follows the real sensory onset")
    require(bool(trace["tone"]) == tone, "tonic probe lineage failed")
    require(trace["motor"] == ([] if motor is None else [[22_000, motor]]), "motor mismatch")
    require(trace["copy"] == ([[22_400, motor]] if copy and motor is not None else []),
            "execution copy mismatch")


def summarize(bundle):
    rows = []
    conditions = set()
    inventory = {}
    refs_by_case = {}
    totals = {arm: Counter() for arm in ARMS}
    for history in bundle["histories"]:
        panel, seed, arm = history["panel"], history["seed"], history["arm"]
        key = panel, seed
        require((*key, arm) not in conditions, "duplicate case")
        conditions.add((*key, arm))
        record = history["native"]
        graph = (record["cells"], record["contacts"], record["graph"])
        require(inventory.setdefault(key, graph) == graph, "nonmatched initial wiring")
        endpoints = history["endpoints"]
        references = [signed_addresses(trace["output"]) for trace in record["reference"]]
        require(len(references) == len(endpoints) == 4, "incomplete context × action panel")
        informative = all(references) and all(
            references[i] != references[j] for i, j in ((0, 1), (2, 3), (0, 2), (1, 3))
        )
        require(refs_by_case.setdefault(key, references) == references, "native references vary by arm")
        dose = Counter()
        for trace in record["training"]:
            require(len(trace["motor"]) == len(trace["copy"]) == 1, "training lacks executed copy")
            dose["physical_pulses"] += len(trace["sensory"])
            dose["changes"] += trace["changes"]
        require(len(record["training"]) == 4 * BLOCKS
                and dose["physical_pulses"] == BLOCKS * sum(x["pulses"] for x in endpoints),
                "training changed dose")
        require(arm != "frozen" or dose["changes"] == 0, "frozen learning drift")
        control_spikes = 0
        for control in CONTROLS:
            for trace, endpoint in zip(record[control], endpoints, strict=True):
                audit_prediction(
                    trace, None if control == "tone_only" else endpoint["motor"],
                    tone=control != "motor_only", copy=control != "cut_copy",
                )
                control_spikes += len(trace["output"]) + len(trace["prediction"])
        counts = {}
        for phase in ("before", "after"):
            found = []
            overlaps = []
            for reference, trace, endpoint in zip(references, record[phase], endpoints, strict=True):
                audit_prediction(trace, endpoint["motor"])
                predicted = signed_addresses(trace["output"])
                found.append(bool(predicted) and predicted == reference)
                overlaps.append({
                    "ref": len(reference), "predicted": len(predicted),
                    "hit": len(reference & predicted), "extra": len(predicted - reference),
                })
            counts[phase] = {"exact": sum(found), "support": overlaps,
                             "complete": informative and all(found) and control_spikes == 0}
        totals[arm].update({
            "before": counts["before"]["complete"], "after": counts["after"]["complete"],
            "exact": counts["after"]["exact"], "informative": informative,
            "control_spikes": control_spikes,
        })
        rows.append({"panel": panel, "seed": seed, "arm": arm, "reference_informative": informative,
                     "control_spikes": control_spikes, "training": dose, **counts})
    expected = set(product(range(len(PANELS)), SEEDS, ARMS))
    require(conditions == expected, "incomplete acquisition conditions")
    positive = totals["chronological"]["after"]
    passed = (
        positive >= 4
        and all(totals[arm]["after"] <= 1 and positive >= totals[arm]["after"] + 3 for arm in ARMS[1:])
        and all(totals[arm]["before"] <= 1 for arm in ARMS)
    )
    return {"passed": passed, "totals": totals, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("record", "verify", "replay"))
    parser.add_argument("--binary", type=Path, default=BINARY)
    options = parser.parse_args()
    if options.op == "record":
        require(not ARCHIVE.exists() and not SUMMARY.exists(), "preserve the first recorded result")
        archive = measure(options.binary.resolve())
        summary = summarize(archive)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, archive)
        runner.save(SUMMARY, summary)
    else:
        archive = runner.load(ARCHIVE)
        summary = summarize(archive)
        require(summary == runner.load(SUMMARY), "archived report mismatch")
        if options.op == "replay":
            replay = measure(options.binary.resolve())
            require(replay["sources"] == archive["sources"] and replay["histories"] == archive["histories"],
                    "exact native replay differs")
    print(summary["passed"], summary["totals"])


if __name__ == "__main__":
    main()
