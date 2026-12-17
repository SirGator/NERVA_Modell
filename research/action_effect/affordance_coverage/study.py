"""Contrast complete physical exposure with self-selected coverage in the same graph."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_policy import study as base

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = range(94701, 94707)
ARMS = ("complete", "self", "frozen")
HORIZON = 168


def episode_list(seed, tonic):
    rng = Random(seed ^ 0x4C82AC)
    options = list(product(sorted(tonic), base.ACTIONS))
    return rng.sample(options, len(options)) + rng.sample(options, len(options))


def measure_run(case, binary, starting, tonic, transitions):
    seed, arm = case
    protocol = episode_list(seed, tonic)
    mode = "frozen" if arm == "frozen" else "local"
    current = starting
    visited = []
    with TemporaryDirectory(prefix="nerva-coverage-") as temp, Popen([binary], stdin=PIPE, stdout=PIPE, cwd=temp) as proc:
        def request(kind, **kwargs):
            reply = exchange(proc, {"op": kind, **kwargs})
            require(reply["op"] == kind, f"unexpected {kind} reply")
            return reply

        init, motor = base.native_policy(request, seed, mode)
        for step, (input_state, action) in enumerate(protocol, 1):
            state = current if arm == "self" else input_state
            proposed, preferred = motor.propose(tonic[state], step)
            selected = preferred if arm == "self" else base.ACTIONS.index(action)
            actual = "wait" if selected is None else base.ACTIONS[selected]
            current, sensors = (state, []) if actual == "wait" else transitions[state, actual]
            receipt = motor.feedback(selected, sensors, step)
            visited.append({"before":state, "after":current, "action":actual,
                            "choice":runner.digest(proposed), "receipt":runner.digest(receipt)})
        answers = []
        for state in sorted(tonic):
            response = request("probe", tonic=tonic[state])
            require(response["opportunity"] == HORIZON + 1 and len(response["brakes"]) == len(base.ACTIONS), "invalid probe")
            answers.append({"state":state,"action":response["action"],"brakes":response["brakes"],"digest":runner.digest(response)})
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native coverage process failed")
    return {"seed":seed,"arm":arm,"init":init,"history":visited,"probes":answers}


def measure(binary):
    start, tonic, transitions = base.load_fixture()
    paths = (binary, base.CORPUS, Path(base.__file__), Path(__file__), HERE / "PLAN.md")
    source = {p.name: checksum(p) for p in paths}
    with ThreadPoolExecutor(max_workers=4) as pool:
        histories = list(pool.map(lambda item: measure_run(item, binary, start, tonic, transitions), product(SEEDS, ARMS)))
    require({p.name: checksum(p) for p in paths} == source, "experiment dependencies drifted")
    return {"sources":source,"histories":histories}


def analyze(bundle):
    _, tonic, transitions = base.load_fixture()
    runs = {}
    totals = Counter()
    budgets = {}
    for history in bundle["histories"]:
        seed, arm, answers = (history[k] for k in ("seed", "arm", "probes"))
        require(budgets.setdefault(seed, history["init"]) == history["init"], "different native budget")
        require((seed,arm) not in runs and {r["state"] for r in answers} == set(tonic), "missing or duplicate probe")
        require(len(history["history"]) == HORIZON and len(answers) == 21, "missing experience")
        count = Counter()
        for row in answers:
            state = row["state"]
            used = row["action"]
            effective = [i for i, key in enumerate(base.ACTIONS) if transitions[state,key][0] != state]
            count["useful"] += used in effective
            count["wait"] += used == "wait"
            count["braked_useful"] += sum(bool(row["brakes"][i]) for i in effective)
            count["all_stopped"] += all(row["brakes"][i] for i in effective)
        count["visited_pairs"] = len({(r["before"],r["action"]) for r in history["history"] if r["action"] != "wait"})
        if arm != "self":
            require(count["visited_pairs"] == 84, "incomplete intervention coverage")
        runs[seed,arm] = count
        for kind,n in count.items():
            totals[arm,kind] += n
    require(set(runs) == set(product(SEEDS, ARMS)), "unmatched design")
    paired = sum(runs[seed,"complete"]["useful"] > runs[seed,"self"]["useful"] for seed in SEEDS)
    passed = totals["complete","useful"] - totals["self","useful"] >= 12 and paired >= 4
    return {"passed":passed,"paired_up":paired,
            "totals":[{"arm":a,"measure":k,"count":v} for (a,k),v in sorted(totals.items())],
            "runs":[{"seed":s,"arm":a,**r} for (s,a),r in sorted(runs.items())]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    parser.add_argument("--binary", type=Path)
    opts = parser.parse_args()
    if opts.mode == "record":
        require(opts.binary is not None, "explicit validated binary required")
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists(), "record would replace an earlier result")
        bundle = measure(opts.binary.resolve())
        result = analyze(bundle)
        runner.save(ARCHIVE, bundle)
        runner.save(RESULTS / "summary.json", result)
    else:
        bundle = runner.load(ARCHIVE)
        result = analyze(bundle)
        require(result == runner.load(RESULTS / "summary.json"), "stored summary differs")
        if opts.mode == "replay":
            require(opts.binary is not None, "explicit validated binary required")
            require(measure(opts.binary.resolve()) == bundle, "continuous history differs on replay")
    print(result["passed"], result["paired_up"], result["totals"])


if __name__ == "__main__":
    main()
