"""Interrupt motor brake output only in cloned states of the four-action replay."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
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
FROZEN_SEEDS = (94601, 94602, 94603)


def key_for(action):
    return "wait" if action == "wait" else base.ACTIONS[action]


def measure_run(source, binary, tonic, transitions):
    seed, mode = source["seed"], source["mode"]
    rows = []
    with TemporaryDirectory(prefix="nerva-cut-brake-") as temp, Popen(
        [binary], stdin=PIPE, stdout=PIPE, cwd=temp
    ) as proc:
        def request(kind, **kwargs):
            reply = exchange(proc, {"op": kind, **kwargs})
            require(reply["op"] == kind, f"unexpected {kind} reply: {reply}")
            return reply

        init, motor = base.native_policy(request, seed, mode)
        require(init == source["init"], "different native budget or initial conditions")
        for expected in source["rows"]:
            n, before = expected["step"], expected["before"]
            intact = request("probe", tonic=tonic[before])
            cut = request("probe", tonic=tonic[before], cut_brakes=True)
            require(intact["opportunity"] == cut["opportunity"] == n, "snapshots refer to different times")
            proposed, actual = motor.propose(tonic[before], n)
            require({**intact, "op": "propose"} == proposed, "probe changed or mismatched the parent")
            require(runner.digest(proposed) == expected["proposal"], "uninterrupted proposal no longer exact")
            require(key_for(proposed["action"]) == expected["action"], "different actual choice")
            if mode == "frozen":
                require(cut == intact, "cut changed an inactive frozen path")
            end, pulses = (before, []) if actual is None else transitions[before, base.ACTIONS[actual]]
            require(end == expected["after"], "different actual physical outcome")
            observed = motor.feedback(actual, pulses, n)
            require(runner.digest(observed) == expected["receipt"], "uninterrupted receipt no longer exact")
            rows.append({"n": n, "before": before, "intact": intact["action"], "cut": cut["action"],
                         "intact_brakes": intact["brakes"], "intact_quorum": intact["quorum_us"],
                         "cut_quorum": cut["quorum_us"], "cut_digest": runner.digest(cut)})
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native cut driver did not exit cleanly")
    return {"seed": seed, "mode": mode, "init": init, "rows": rows}


def measure(binary):
    _, tonic, transitions = base.load_fixture()
    histories = runner.load(base.ARCHIVE)["histories"]
    subset = [r for r in histories if r["mode"] == "local" or (r["mode"] == "frozen" and r["seed"] in FROZEN_SEEDS)]
    files = (binary, base.CORPUS, base.ARCHIVE, Path(base.__file__), Path(__file__), HERE / "PLAN.md")
    hashes = {p.name: checksum(p) for p in files}
    with ThreadPoolExecutor(max_workers=3) as pool:
        runs = list(pool.map(lambda row: measure_run(row, binary, tonic, transitions), subset))
    require(hashes == {p.name: checksum(p) for p in files}, "experiment input drifted")
    return {"sources": hashes, "runs": runs}


def analyze(bundle):
    _, _, transitions = base.load_fixture()
    by_seed = []
    totals = {mode: Counter() for mode in ("local", "frozen")}
    observed = set()
    for run in bundle["runs"]:
        seed, mode = run["seed"], run["mode"]
        require((seed, mode) not in observed and len(run["rows"]) == base.HORIZON, "unmatched cut history")
        observed.add((seed, mode))
        counts = Counter()
        for row in run["rows"]:
            before = row["before"]
            paths = [i for i, key in enumerate(base.ACTIONS) if transitions[before, key][0] != before]
            intact, cut = row["intact"] in paths, row["cut"] in paths
            all_braked = all(row["intact_brakes"][i] for i in paths)
            counts["rescues"] += cut and not intact
            counts["losses"] += intact and not cut
            counts["changed"] += row["cut"] != row["intact"]
            counts["all_braked"] += all_braked
            counts["all_braked_rescues"] += all_braked and cut and not intact
            counts["all_braked_losses"] += all_braked and intact and not cut
        totals[mode].update(counts)
        by_seed.append({"seed": seed, "mode": mode, **counts})
    wins = sum(r["rescues"] > r["losses"] for r in by_seed if r["mode"] == "local")
    require(observed == {(n, "local") for n in base.SEEDS} | {(n, "frozen") for n in FROZEN_SEEDS}, "incomplete cohorts")
    passed = totals["local"]["rescues"] - totals["local"]["losses"] >= 24 and wins >= 8 and not totals["frozen"]["changed"]
    return {"passed": passed, "paired_wins": wins, "totals": totals, "by_seed": by_seed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    parser.add_argument("--binary", type=Path)
    args = parser.parse_args()
    summary = RESULTS / "summary.json"
    if args.mode == "record":
        require(args.binary is not None, "provide the validated protection host")
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists() and not summary.exists(), "record would replace an earlier result")
        result = measure(args.binary.resolve())
        report = analyze(result)
        runner.save(ARCHIVE, result)
        runner.save(summary, report)
    else:
        result = runner.load(ARCHIVE)
        report = analyze(result)
        require(report == runner.load(summary), "stored summary differs")
        if args.mode == "replay":
            require(args.binary is not None, "provide the validated protection host")
            require(measure(args.binary.resolve()) == result, "native history differs on replay")
    print(report)


if __name__ == "__main__":
    main()
