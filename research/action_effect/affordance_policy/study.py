"""Run independent four-action policies against all measured Debian transitions."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from csv import DictReader
from itertools import product
from pathlib import Path
from random import Random
from statistics import median
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum


HERE = Path(__file__).resolve().parent
CORPUS = HERE.parent / "affordance_lab/results/observations.json.gz"
STATE_TABLE = HERE.parent / "affordance_lab/results/states.csv"
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = range(94601, 94613)
ACTIONS = ("up", "down", "ret", "esc")
MODES = ("local", "frozen", "copy_off", "uniform")
HORIZON = 64


def load_fixture():
    reference = runner.load(CORPUS)["sessions"][1]
    require(reference["arm"] == "reference", "expected the full physical transition matrix")
    effects = {tuple(p["pair"]): p["pulse"] for p in reference["effects"]}
    tonic = reference["tonic"]
    start = reference["records"][0]["before"]
    transitions = {
        (row["before"], row["action"]): (row["after"], effects[row["before"], row["after"]])
        for row in reference["records"] if row["phase"] == "test"
    }
    require(len(tonic) == 21 and set(transitions) == set(product(tonic, ACTIONS)), "incomplete transition matrix")
    require(all((before != end) == bool(pulses) for (before, _), (end, pulses) in transitions.items()),
            "visible effects and rescued sensory activity disagree")
    return start, tonic, transitions


def native_policy(request, seed, mode):
    shuffled = Random(seed ^ 0xC824BCA4).sample(range(32), 32)
    cohorts = [sorted(shuffled[start:start + 8]) for start in range(0, 32, 8)]
    init = request("init", seed=seed, mode=mode, motor_groups=cohorts)
    return init, MotorChannels(request, mode, cohorts)


class MotorChannels:
    def __init__(self, request, mode, groups):
        self.request = request
        self.mode = mode
        self.groups = groups

    def propose(self, tonic, step):
        row = self.request("propose", tonic=tonic)
        times = []
        for group in self.groups:
            seen = set()
            crossing = None
            for time, port in row["spikes"]:
                if port in group:
                    seen.add(port)
                    if len(seen) == 6:
                        crossing = time
                        break
            times.append(crossing)
        choices = sorted((t, i) for i, t in enumerate(times) if t is not None)
        winner = (choices[0][1] if choices and (len(choices) == 1 or choices[1][0] - choices[0][0] >= 390)
                  else "wait")
        require(row["action"] == winner and row["quorum_us"] == times and row["opportunity"] == step,
                "unverified motor decision")
        require(self.mode not in ("frozen", "copy_off") or not row["changes"], "control acquired unsupported weights")
        return row, winner if winner != "wait" else None

    def feedback(self, selected, pulses, step):
        motor = selected if selected is not None else "wait"
        receipt = self.request("feedback", motor=motor, pulses=pulses)
        sent = [] if selected is None or self.mode == "copy_off" else [[65_000, selected]]
        require(receipt["motor"] == motor and receipt["opportunity"] == step and receipt["motor_copy"] == sent,
                "native echo disagrees with delivered action")
        require(pulses or not receipt["observations"], "effect observation without sensory pulses")
        return receipt


def history(seed, mode, start, tonic, transitions, binary):
    scene = start
    rows = []
    rng = Random(seed ^ 0x6E34BA18)
    def apply(step, action, proposals=None, receipt=None):
        nonlocal scene
        end, pulses = (scene, []) if action == "wait" else transitions[scene, action]
        rows.append({"step": step, "before": scene, "after": end, "action": action, "input_count": len(pulses),
                     "proposal": runner.digest(proposals) if proposals else None,
                     "receipt": runner.digest(receipt) if receipt else None})
        scene = end

    if mode == "uniform":
        for step in range(1, HORIZON + 1):
            apply(step, rng.choice(ACTIONS))
        return {"seed": seed, "mode": mode, "init": None, "rows": rows}

    with TemporaryDirectory(prefix="nerva-affordance-policy-") as temp, Popen([binary], stdin=PIPE, stdout=PIPE, cwd=temp) as proc:
        def request(kind, **kwargs):
            reply = exchange(proc, {"op": kind, **kwargs})
            require(reply["op"] == kind, f"unexpected {kind} reply: {reply}")
            return reply

        init, observations = native_policy(request, seed, mode)
        for step in range(1, HORIZON + 1):
            proposal, selected = observations.propose(tonic[scene], step)
            action = ACTIONS[selected] if selected is not None else "wait"
            _, pulses = (scene, []) if action == "wait" else transitions[scene, action]
            receipt = observations.feedback(selected, pulses, step)
            apply(step, action, proposal, receipt)
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native policy terminated with an error")
    return {"seed": seed, "mode": mode, "init": init, "rows": rows}


def measure(binary):
    start, tonic, transitions = load_fixture()
    paths = (binary, CORPUS, STATE_TABLE, Path(__file__), HERE / "PLAN.md")
    source = {p.name: checksum(p) for p in paths}
    with ThreadPoolExecutor(max_workers=4) as pool:
        histories = list(pool.map(lambda item: history(*item, start, tonic, transitions, binary), product(SEEDS, MODES)))
    require({p.name: checksum(p) for p in paths} == source, "experiment dependencies drifted")
    return {"sources": source, "histories": histories}


def score(bundle):
    start, _, transitions = load_fixture()
    with STATE_TABLE.open(newline="") as state_rows:
        states = {row["screen"]: row["state"].split("/") for row in DictReader(state_rows)}
    require(len(states) == 21, "missing external visit labels")
    metrics = {}
    for data in bundle["histories"]:
        seed, mode, rows = (data[key] for key in ("seed", "mode", "rows"))
        require(len(rows) == HORIZON and (seed, mode) not in metrics, "missing or duplicate run")
        seen = {start}
        changed = 0
        waits = 0
        previous = start
        edges = set()
        for step, row in enumerate(rows, 1):
            action = row["action"]
            require(row["step"] == step and row["before"] == previous, "no continuity between physical observations")
            end, pulses = (previous, []) if action == "wait" else transitions[previous, action]
            require(row["after"] == end and row["input_count"] == len(pulses), "wrong physical effect")
            seen.add(end)
            changed += previous != end
            waits += action == "wait"
            if previous != end:
                edges.add((previous, end))
            previous = end
        pages = [states[image] for image in seen if len(states[image]) == 3]
        metrics[seed, mode] = {"seed": seed, "mode": mode, "unique": len(seen), "moved": changed,
                               "waits": waits, "edges": len(edges), "pages": len(pages),
                               "documents": len({tuple(path[:2]) for path in pages})}
    require(set(metrics) == set(product(SEEDS, MODES)), "unmatched starts and arms")
    totals = Counter()
    gain = {mode: [] for mode in ("frozen", "uniform")}
    winning = 0
    for seed in SEEDS:
        own = metrics[seed, "local"]["unique"]
        paired = {mode: own - metrics[seed, mode]["unique"] for mode in gain}
        winning += all(n > 0 for n in paired.values())
        for mode, value in paired.items():
            gain[mode].append(value)
        for mode in MODES:
            row = metrics[seed, mode]
            for key in ("moved", "waits", "unique", "edges", "pages", "documents"):
                totals[mode, key] += row[key]
    passed = (winning >= 8 and all(median(counts) >= 2 for counts in gain.values()) and totals["local", "waits"] <= 8 * len(SEEDS)
              and all(totals["local", "moved"] > totals[mode, "moved"] for mode in MODES[1:]))
    return {"passed": passed, "paired_wins": winning, "median_diversity_delta": {k: median(v) for k, v in gain.items()},
            "totals": {mode: {k: totals[mode, k] for k in ("moved", "waits", "unique", "edges", "pages", "documents")} for mode in MODES},
            "runs": list(metrics.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    if args.mode == "record":
        require(args.binary is not None, "explicit validated four-port host required")
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists(), "record would replace an earlier result")
        bundle = measure(args.binary.resolve())
        report = score(bundle)
        runner.save(ARCHIVE, bundle)
        runner.save(RESULTS / "summary.json", report)
    else:
        bundle = runner.load(ARCHIVE)
        report = score(bundle)
        require(report == runner.load(RESULTS / "summary.json"), "stored summary differs")
        if args.mode == "replay":
            require(args.binary is not None, "explicit validated four-port host required")
            require(measure(args.binary.resolve()) == bundle, "continuous history differs on replay")
    print(f"{len(bundle['histories'])} histories, diversity gate {report['passed']}, paired wins {report['paired_wins']}")


if __name__ == "__main__":
    main()
