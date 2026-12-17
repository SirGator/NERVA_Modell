"""Compare the persistent NDJSON host against archived batch histories."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import PIPE, Popen
from tempfile import TemporaryFile

from action_effect.debian_goal_choice.timing_native import study as batch
from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

LAB = batch.LAB
BINARY = LAB / "target/release/nerva-debian-timing-goal-online"
CASES = (
    (93531, "chronological"),
    (93532, "swapped"),
    (93533, "trace_off"),
    (93534, "collapsed"),
)


def check(record, training, goals):
    case = (record["seed"], record["arm"])
    job, _ = batch.request(*case, training, goals)
    require(runner.digest(job) == record["request"], f"Different batch input for {case}")
    init = {k: v for k, v in job.items() if k not in ("episodes", "probes")}
    init["op"] = "init"
    evidence = {k: record[k] for k in ("cells", "contacts", "graph", "wiring", "quorum")}
    probe = {"op": "probe", "goal": job["probes"][0]}

    with TemporaryFile() as logs, Popen([BINARY], stdin=PIPE, stdout=PIPE, stderr=logs) as host:
        require(exchange(host, probe)["op"] == "error", "Probe before init was admitted")
        require(exchange(host, init) == {"op": "init", **evidence}, f"Topology changed for {case}")
        for goal, expected in zip(job["probes"], record["before"], strict=True):
            require(
                exchange(host, {"op": "probe", "goal": goal}) == {"op": "probe", "decision": expected},
                f"Initial probe differs for {case}",
            )
        episodes = zip(job["episodes"], record["acquisition"], strict=True)
        for index, (episode, expected) in enumerate(episodes):
            if index == len(job["episodes"]) // 2:
                first = exchange(host, probe)
                require(first["op"] == "probe", "Intermediate probe failed")
                bad = {"op": "experience", "episode": {**episode, "motor_ports": [2, 2]}}
                require(exchange(host, bad)["op"] == "error", "Invalid experience was admitted")
                require(exchange(host, init)["op"] == "error", "Duplicate init reset the tissue")
                require(exchange(host, probe) == first, "A probe or invalid message changed state")
            observed = exchange(host, {"op": "experience", "episode": episode})
            require(observed == {"op": "experience", "trace": expected},
                    f"Experience {index} differs for {case}")
        for goal, expected in zip(job["probes"], record["after"], strict=True):
            observed = exchange(host, {"op": "probe", "goal": goal})
            require(observed == {"op": "probe", "decision": expected}, f"Final probe differs for {case}")
        host.stdin.close()
        require(host.wait(timeout=10) == 0, f"Native stream did not exit for {case}")
    return len(job["episodes"]), 2 * len(job["probes"]) + 2


def main():
    archived = runner.load(batch.OUT / "observations.json.gz")
    for path, digest in archived["sources"].items():
        require(checksum(LAB / path) == digest, f"Archived evidence changed {path}")
    references = {(r["seed"], r["arm"]): r for r in archived["records"]}
    training, goals = batch.sources()
    binary = checksum(BINARY)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda case: check(references[case], training, goals), CASES))
    require(checksum(BINARY) == binary, "Online binary changed during verification")
    print(
        f"{len(results)} full sessions, {sum(x for x, _ in results)} identical native acquisition "
        f"traces, {sum(y for _, y in results)} goal replies checked"
    )


if __name__ == "__main__":
    main()
