"""Locate the four-action policy's measured sensory and motor bottlenecks."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner

from . import study


def diagnose(history, binary, tonic, transitions):
    counts = Counter()
    visits = Counter()
    with TemporaryDirectory(prefix="nerva-affordance-diagnose-") as temp, Popen([binary], stdin=PIPE, stdout=PIPE, cwd=temp) as proc:
        def request(kind, **kwargs):
            reply = exchange(proc, {"op": kind, **kwargs})
            require(reply["op"] == kind, f"unexpected {kind} reply")
            return reply

        init, observations = study.native_policy(request, history["seed"], history["mode"])
        require(init == history["init"], "changed initial native budget")
        for row in history["rows"]:
            step, before, after = row["step"], row["before"], row["after"]
            proposal, selected = observations.propose(tonic[before], step)
            require(runner.digest(proposal) == row["proposal"], "diagnostic proposal drifted")
            actual = study.ACTIONS[selected] if selected is not None else "wait"
            require(actual == row["action"], "diagnostic action diverged")
            receipt = observations.feedback(selected, [] if actual == "wait" else transitions[before, actual][1], step)
            require(runner.digest(receipt) == row["receipt"], "diagnostic feedback drifted")
            counts["slots"] += 1
            counts["changes"] += proposal["changes"]
            counts["visible_effects"] += before != after
            counts["visible_without_observation"] += before != after and not receipt["observations"]
            counts["no_effect_with_observation"] += before == after and bool(receipt["observations"])
            valid = [index for index, key in enumerate(study.ACTIONS) if transitions[before, key][0] != before]
            braked = {i for i, count in enumerate(proposal["brakes"]) if count}
            counts["slots_with_effective_brake"] += bool(braked.intersection(valid))
            counts["slots_all_effective_braked"] += set(valid) <= braked
            counts["slots_ineffective_braked"] += bool(braked.difference(valid))
            counts["effective_routes_braked"] += len(braked.intersection(valid))
            counts["ineffective_routes_braked"] += len(braked.difference(valid))
            counts["effective_routes_available"] += len(valid)
            counts["ineffective_routes_available"] += 4 - len(valid)
            counts["same_action_while_useful_braked"] += selected is not None and before == after and bool(braked.intersection(valid))
            counts["wait_while_useful_braked"] += selected is None and bool(braked.intersection(valid))
            visits[before] += 1
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "diagnostic process failed")
    return {"seed": history["seed"], "mode": history["mode"], "counts":dict(counts), "large_visit_count":max(visits.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    _, tonic, transitions = study.load_fixture()
    selected = [r for r in runner.load(study.ARCHIVE)["histories"] if r["mode"] in ("local", "frozen")]
    binary = args.binary.resolve()
    with ThreadPoolExecutor(max_workers=4) as pool:
        per_seed = list(pool.map(lambda history: diagnose(history, binary, tonic, transitions), selected))
    totals = {mode: Counter() for mode in ("local", "frozen")}
    for row in per_seed:
        totals[row["mode"]].update(row["counts"])
    result = {"per_seed": per_seed, "totals": totals}
    path = study.RESULTS / "diagnosis.json"
    if args.record:
        require(not path.exists(), "record would replace an earlier diagnosis")
        runner.save(path, result)
    else:
        require(result == runner.load(path), "diagnostic totals differ")
    print(result["totals"])


if __name__ == "__main__":
    main()
