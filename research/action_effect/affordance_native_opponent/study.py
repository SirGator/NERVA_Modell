"""Preregistered native crossed predecessor contrast in the archived Debian room."""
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

HERE = Path(__file__).resolve().parent
BINARY = HERE.parents[1] / "target/release/nerva-affordance-opponent"
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
SEEDS = (95211, 95212, 95213)
KEYS = ("up", "down")
STATES = ("2", "3")
BLOCKS = 8


def addresses(pulses):
    return {address for _, address in pulses}


def fixture():
    _, tonic, transitions = room.load_fixture()
    with room.STATE_TABLE.open(newline="") as file:
        labels = {row["state"]: row["screen"] for row in DictReader(file)}
    return {label: tonic[screen] for label, screen in labels.items()}, {
        (label, key): transitions[screen, key][1] for label, screen in labels.items() for key in KEYS
    }


def acquire(case, binary, tone, effect):
    seed, learns = case
    with Popen([binary], stdin=PIPE, stdout=PIPE) as proc:
        def request(kind, **fields):
            response = exchange(proc, {"op": kind, **fields})
            require(response["op"] == kind, f"invalid {kind} reply: {response}")
            return response

        init = request("init", seed=seed, ports=2, learning=learns, relay=True)
        before = request("probe", tonic=tone["2"])
        random = Random(seed ^ 0xDEB920)
        conditions = list(product(STATES, range(len(KEYS))))
        receipts = []
        for _ in range(BLOCKS):
            for state, port in random.sample(conditions, len(conditions)):
                physical = effect[state, KEYS[port]]
                received = request("experience", tonic=tone[state], motor=port, pulses=physical)
                require(received["copy"] == [[46_000, port]]
                        and addresses(received["sensory"]) == addresses(physical), "missing executed copy or arrival")
                receipts.append({"state": state, "port": port, "receipt": received})
        probes = {}
        for prior, arrival in [("1", 1), ("3", 0)]:
            physical = effect[prior, KEYS[arrival]]
            probes[prior] = {
                "intact": request("probe", tonic=tone["2"], trace=physical, trace_motor=arrival),
                "relay_off": request("probe", tonic=tone["2"], trace=physical, trace_motor=arrival, relay=False),
                "unauthenticated": request("probe", tonic=tone["2"], trace=physical, trace_motor="wait"),
            }
        probes["withheld"] = request("probe", tonic=tone["2"], trace=[], trace_motor=1)
        probes["tonic_absent"] = request("probe", tonic=[], trace=effect["1", "down"], trace_motor=1)
        # Compare a normal proposal with the same authoritative state's diagnostic fork.
        expected = request("probe", tonic=tone["2"])
        actual = request("propose", tonic=tone["2"])
        require({**expected, "op": "propose"} == actual, "diagnostic fork changed the parent")
        action = actual["action"]
        physical = [] if action == "wait" else effect["2", KEYS[action]]
        acknowledged = request("feedback", motor=action, pulses=physical)
        follow = request("probe", tonic=tone["2"])
        explicit = request("probe", tonic=tone["2"], trace=physical, trace_motor=action)
        require(follow == explicit, "ordinary acknowledgement did not create its native trace")
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native host failed after acquisition")
    return {"seed": seed, "learns": learns, "init": init, "before": before, "receipts": receipts,
            "probes": probes, "normal": [actual, acknowledged, follow]}


def analyze(bundle):
    _, effect = fixture()
    expected = [addresses(effect["2", key]) for key in KEYS]
    rows = []
    for run in bundle["runs"]:
        probes = run["probes"]
        require(not any(run["before"]["forecast"]), "untrained copy generated a forecast")
        require(not any(probes["tonic_absent"]["forecast"]), "preparation alone generated a forecast")
        require(not any(probes["withheld"]["opponent_us"]), "empty trace activated the opponent")
        successes = []
        for prior, continuation in [("1", 1), ("3", 0)]:
            inverse = 1 - continuation
            intact = probes[prior]["intact"]
            baseline = probes[prior]["relay_off"]
            unauthenticated = probes[prior]["unauthenticated"]
            require(intact["forecast"] == baseline["forecast"], "motor-only cut changed forecasts")
            require(not any(unauthenticated["opponent_us"]), "uncopied sensor trace activated the opponent")
            support = [addresses(point) for point in intact["forecast"]]
            exact = support == expected
            require(all(time < min(baseline["quorum_us"]) for copy in intact["forecast"] for time, _ in copy),
                    "forecast after first motor admission")
            opposed = (
                intact["opponent_us"][inverse] is not None
                and intact["opponent_us"][continuation] is None
                and intact["quorum_us"][inverse] > baseline["quorum_us"][inverse]
                and intact["quorum_us"][continuation] == baseline["quorum_us"][continuation]
            )
            successes.append(exact and opposed and intact["action"] == continuation)
        changed = sum(row["receipt"]["changes"] for row in run["receipts"])
        require(run["learns"] or changed == 0, "weight change in frozen acquisition")
        rows.append({"seed": run["seed"], "learns": run["learns"], "directions": successes,
                     "exact_twin": all(successes), "weight_changes": changed})
    passed = sum(row["exact_twin"] for row in rows if row["learns"]) >= 2
    passed &= not any(row["exact_twin"] for row in rows if not row["learns"])
    return {"passed": passed, "rows": rows}


def measure(binary):
    tone, effect = fixture()
    files = (room.CORPUS, room.STATE_TABLE, Path(room.__file__), HERE / "PLAN.md", Path(__file__),
             HERE / "Cargo.toml", HERE / "Cargo.lock", *sorted((HERE / "src").glob("*.rs")))
    sources = {str(path.relative_to(HERE.parents[1])): checksum(path) for path in files}
    digest = checksum(binary)
    with ThreadPoolExecutor(max_workers=3) as pool:
        runs = list(pool.map(lambda case: acquire(case, binary, tone, effect), product(SEEDS, (True, False))))
    require(digest == checksum(binary), "binary changed during experiment")
    require(sources == {str(path.relative_to(HERE.parents[1])): checksum(path) for path in files},
            "source changed during experiment")
    return {"binary": digest, "sources": sources, "runs": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("record", "verify", "replay"))
    parser.add_argument("--binary", default=BINARY, type=Path)
    options = parser.parse_args()
    binary = options.binary.resolve()
    summary_file = RESULTS / "summary.json"
    if options.op == "record":
        require(not ARCHIVE.exists() and not summary_file.exists(), "preserve original registration")
        archive = measure(binary)
        report = analyze(archive)
        RESULTS.mkdir(exist_ok=True)
        runner.save(ARCHIVE, archive)
        runner.save(summary_file, report)
    else:
        archive = runner.load(ARCHIVE)
        report = analyze(archive)
        require(report == runner.load(summary_file), "summary differs from raw recordings")
        if options.op == "replay":
            rerun = measure(binary)
            require(rerun["sources"] == archive["sources"] and rerun["runs"] == archive["runs"],
                    "native replay differs from archived decisions and rasters")
    print(report)


if __name__ == "__main__":
    main()
