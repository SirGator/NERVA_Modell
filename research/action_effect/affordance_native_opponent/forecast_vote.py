"""Paired four-port assay for positive native eligibility of the early vote."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from csv import DictReader
from itertools import product
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_policy import study as room
from .study import BINARY, HERE, addresses

PANELS = (("1", "1/1", "1/2"), ("2", "2/1", "2/2"))
SEEDS = (95331, 95332, 95333)
ARMS = ("direct", "forecast", "frozen")
BLOCKS = 8
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "forecast_vote.json.gz"
SUMMARY = RESULTS / "forecast_vote_summary.json"


def fixture():
    _, tone, transitions = room.load_fixture()
    with room.STATE_TABLE.open(newline="") as file:
        labels = {row["state"]: row["screen"] for row in DictReader(file)}
    return tone, transitions, labels


def run_case(case, binary, tone, transitions, labels):
    seed, panel, arm = case
    p, q, r = (labels[x] for x in PANELS[panel])
    keys = Random(seed ^ 0x6B3691CD).sample(list(room.ACTIONS), len(room.ACTIONS))
    exits = [transitions[q, key] for key in keys]
    with Popen([binary], stdin=PIPE, stdout=PIPE) as proc:
        def request(kind, **fields):
            response = exchange(proc, {"op": kind, **fields})
            require(response["op"] == kind, f"invalid {kind} reply: {response}")
            return response

        init = request("init", seed=seed, ports=4, relay=True, learning=arm != "frozen",
                       early_vote_requires_forecast=arm != "direct")
        before = request("probe", tonic=tone[q])
        order = Random(seed ^ 0x4C188130)
        changes = 0
        for _ in range(BLOCKS):
            for port in order.sample(range(len(keys)), len(keys)):
                pulses = exits[port][1]
                receipt = request("experience", tonic=tone[q], motor=port, pulses=pulses)
                require(receipt["copy"] == [[46_000, port]]
                        and addresses(receipt["sensory"]) == addresses(pulses), "unconfirmed sensorimotor episode")
                changes += receipt["changes"]
        probes = []
        for prior, other in [(p, r), (r, p)]:
            incoming = next(i for i, key in enumerate(keys) if transitions[prior, key][0] == q)
            inverse = next(i for i, (after, _) in enumerate(exits) if after == prior)
            continuation = next(i for i, (after, _) in enumerate(exits) if after == other)
            packet = transitions[prior, keys[incoming]][1]
            args = {"tonic": tone[q], "trace": packet, "trace_motor": incoming}
            intact = request("probe", **args)
            cut = request("probe", **args, relay=False)
            probes.append({"incoming": incoming, "inverse": inverse, "continuation": continuation,
                           "intact": intact, "relay_off": cut})
        empty = request("probe", tonic=tone[q], trace=[], trace_motor="wait")
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native host failed after acquisition")
    return {"seed": seed, "panel": panel, "arm": arm, "init": init, "before": before,
            "changes": changes, "keys": keys, "probes": probes, "empty": empty}


def measure(binary):
    tone, transitions, labels = fixture()
    files = (room.CORPUS, room.STATE_TABLE, Path(room.__file__), HERE / "FORECAST_VOTE_PLAN.md",
             Path(__file__), HERE / "Cargo.toml", HERE / "Cargo.lock", *sorted((HERE / "src").glob("*.rs")))
    sources = {str(path.relative_to(HERE.parents[1])): checksum(path) for path in files}
    digest = checksum(binary)
    with ThreadPoolExecutor(max_workers=4) as pool:
        cases = product(SEEDS, range(len(PANELS)), ARMS)
        runs = list(pool.map(lambda case: run_case(case, binary, tone, transitions, labels), cases))
    require(digest == checksum(binary), "binary changed during experiment")
    require(sources == {str(path.relative_to(HERE.parents[1])): checksum(path) for path in files},
            "source changed during experiment")
    return {"binary": digest, "sources": sources, "runs": runs}


def analyze(bundle):
    _, transitions, labels = fixture()
    rows = []
    inventories = {}
    seen = set()
    for run in bundle["runs"]:
        seed, panel, arm = (run[k] for k in ("seed", "panel", "arm"))
        key = seed, panel
        require((*key, arm) not in seen, "duplicate observation")
        seen.add((*key, arm))
        require(inventories.setdefault(key, run["init"]) == run["init"], "nonmatched anatomy or timing")
        q = labels[PANELS[panel][1]]
        actual = [transitions[q, physical] for physical in run["keys"]]
        expected = [addresses(pulses) for _, pulses in actual]
        require(not any(run["before"]["forecast"]), "initial graph contains effect forecast")
        require(arm != "frozen" or not run["changes"], "frozen arm acquired weights")
        for port, forecast in enumerate(run["empty"]["forecast"]):
            empty = run["empty"]
            ready = empty["ready_us"][port]
            require(ready == (forecast[0][0] + 100 if forecast else None), "native readiness did not follow forecast")
            if arm != "direct" and not forecast:
                require(empty["quorum_us"][port] == empty["prepared_us"][port] + 20_000,
                        "unsupported port lost delayed access or voted early")
            else:
                require(empty["quorum_us"][port] == empty["prepared_us"][port] + 4_000,
                        "eligible port lost its native early vote")
        evidence = []
        for pair in run["probes"]:
            intact, cut = pair["intact"], pair["relay_off"]
            inverse = pair["inverse"]
            support = [addresses(pulses) for pulses in intact["forecast"]]
            require(intact["forecast"] == cut["forecast"], "local relay cut changed forecasts")
            action = intact["action"]
            productive = action != "wait" and actual[action][0] != q
            support_exact = support == expected
            selective = (
                intact["opponent_us"][inverse] is not None
                and all(time is None for i, time in enumerate(intact["opponent_us"]) if i != inverse)
                and intact["quorum_us"][inverse] == cut["quorum_us"][inverse] + 16_000
                and all(time == cut["quorum_us"][i] for i, time in enumerate(intact["quorum_us"]) if i != inverse)
            )
            evidence.append({
                "useful": productive, "continuation": action == pair["continuation"],
                "selective": selective, "exact_support": support_exact,
                "early_unpredicted": any(
                    not support[i] and time == intact["prepared_us"][i] + 4_000
                    for i, time in enumerate(intact["quorum_us"])
                ),
                "qualifies": productive and action != inverse and selective and support_exact,
            })
        rows.append({"seed": seed, "panel": panel, "arm": arm, "evidence": evidence,
                     "exact_twin": all(e["qualifies"] for e in evidence)})
    require(seen == set(product(SEEDS, range(len(PANELS)), ARMS)), "incomplete confirmation")
    totals = {
        arm: {
            "pairs": sum(row["exact_twin"] for row in rows if row["arm"] == arm),
            **{
                key: sum(evidence[key] for row in rows if row["arm"] == arm for evidence in row["evidence"])
                for key in ("useful", "continuation", "selective", "exact_support", "early_unpredicted")
            },
        } for arm in ARMS
    }
    count = totals["forecast"]["pairs"]
    passed = count >= 4 and all(count >= totals[arm]["pairs"] + 2 for arm in ("direct", "frozen"))
    return {"passed": passed, "totals": totals, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("record", "verify", "replay"))
    parser.add_argument("--binary", default=BINARY, type=Path)
    options = parser.parse_args()
    binary = options.binary.resolve()
    if options.op == "record":
        require(not ARCHIVE.exists() and not SUMMARY.exists(), "preserve predeclared confirmation")
        archive = measure(binary)
        report = analyze(archive)
        runner.save(ARCHIVE, archive)
        runner.save(SUMMARY, report)
    else:
        archive = runner.load(ARCHIVE)
        report = analyze(archive)
        require(report == runner.load(SUMMARY), "archived report mismatch")
        if options.op == "replay":
            rerun = measure(binary)
            require(rerun["sources"] == archive["sources"] and rerun["runs"] == archive["runs"],
                    "native replay differed")
    print(report["passed"], report["totals"])


if __name__ == "__main__":
    main()
