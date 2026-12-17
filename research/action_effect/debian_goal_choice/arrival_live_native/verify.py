"""Compare all persistent local-arrival runs with their published batch traces."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from subprocess import PIPE, Popen, TimeoutExpired
from tempfile import TemporaryFile

from action_effect.debian_goal_choice.arrival import study as batch
from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum


LAB = batch.phase.LAB
BINARY = LAB / "target/release/nerva-debian-goal-arrival-live"
INVENTORY = ("cells", "contacts", "graph", "quorum")


def compare_probes(host, goals, expected, location):
    for goal, decision in zip(goals, expected, strict=True):
        observed = exchange(host, {"op": "probe", "goal": goal})
        require(observed == {"op": "probe", "decision": decision}, f"Probe differs: {location}")
    return len(goals)


def check(case):
    (seed, arm, mode), request, reference = case
    require(runner.digest(request) == reference["request"], f"Archived request differs: {case[0]}")
    job = request["job"]
    init = {"op": "init", "seed": seed, "mode": mode, "motor_groups": job["motor_groups"]}
    goals = job["probes"]
    probe = {"op": "probe", "goal": goals[0]}
    expected_inventory = {"op": "init", **{key: reference[key] for key in INVENTORY}}
    checkpoints = {3 * stage["blocks"]: stage["after"] for stage in reference["checkpoints"]}
    require(len(checkpoints) == 6, f"Unexpected published checkpoint grid: {case[0]}")
    with TemporaryFile() as logs, Popen([BINARY], stdin=PIPE, stdout=PIPE, stderr=logs) as host:
        try:
            require(exchange(host, probe)["op"] == "error", "Probe admitted before init")
            require(exchange(host, init) == expected_inventory, f"Inventory differs: {case[0]}")
            checked = compare_probes(host, goals, reference["before"], (*case[0], 0))
            episodes = zip(job["episodes"], reference["acquisition"], strict=True)
            for index, (episode, trace) in enumerate(episodes, 1):
                observed = exchange(host, {"op": "experience", "episode": episode})
                require(observed == {"op": "experience", "trace": trace},
                        f"Acquisition trace differs: {case[0]}, frame {index}")
                if index == 144:
                    invalid = {"op": "experience", "episode": {**episode, "motor_ports": [3, 3]}}
                    require(exchange(host, invalid)["op"] == "error", "Invalid motor ports accepted")
                    require(exchange(host, init)["op"] == "error", "A second init reset the tissue")
                if index in checkpoints:
                    checked += compare_probes(host, goals, checkpoints[index], (*case[0], index))
        finally:
            host.stdin.close()
            try:
                status = host.wait(timeout=10)
            except TimeoutExpired:
                host.kill()
                host.wait()
                raise
        require(status == 0, f"Stream exited with {status}: {case[0]}")
    return len(job["episodes"]), checked


def main():
    archive = runner.load(batch.ARCHIVE)
    for path, digest in archive["sources"].items():
        require(checksum(LAB / path) == digest, f"Batch evidence changed: {path}")
    keys = ("seed", "arm", "mode")
    references = {tuple(row[key] for key in keys): row for row in archive["records"]}
    wanted = {(seed, arm, mode): request for seed, arm, mode, request in batch.cases()}
    modes = Counter(mode for _, _, mode in wanted)
    require(len(archive["records"]) == len(references) == 96 and wanted.keys() == references.keys(),
            "Archive does not cover the planned histories")
    require(modes == {mode: 24 for mode in batch.MODES}, "Unexpected mode denominators")
    binary = checksum(BINARY)
    cases = [(key, request, references[key]) for key, request in wanted.items()]
    with ThreadPoolExecutor(max_workers=4) as pool:
        counts = list(pool.map(check, cases))
    require(checksum(BINARY) == binary, "Stream binary changed during verification")
    print(f"{len(counts)} sessions, {sum(n for n, _ in counts)} identical experience traces, "
          f"{sum(n for _, n in counts)} identical probe decisions")


if __name__ == "__main__":
    main()
