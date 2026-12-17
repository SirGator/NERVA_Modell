"""Check an exact, durable restart using a published physiological replay."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
from pathlib import Path
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory, TemporaryFile

from action_effect.debian_goal_choice.timing_native import study as batch
from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = batch.LAB
BINARY = LAB / "target/release/nerva-debian-timing-goal-checkpoint"
REPORT = HERE / "results" / "verification.json"
CASE = (93531, "chronological")
MIDPOINT = 48


@contextmanager
def connection():
    with TemporaryFile() as logs, Popen([BINARY], stdin=PIPE, stdout=PIPE, stderr=logs) as host:
        try:
            yield host
        finally:
            host.stdin.close()
            require(host.wait(timeout=10) == 0, "Native checkpoint host exited with an error")


def decline(host, request, message):
    result = exchange(host, request)
    require(result["op"] == "error" and message in result["message"], f"Expected refusal: {request}")


def init_message(job):
    return {"op": "init", **{k: v for k, v in job.items() if k not in ("episodes", "probes")}}


def send_episode(host, sequence, episode, trace):
    answer = exchange(host, {"op": "experience", "sequence": sequence, "episode": episode})
    require(answer == {"op": "experience", "trace": trace, "next_sequence": sequence + 1},
            f"Native trace differs at sequence {sequence}")
    return answer["trace"]


def probe(host, goal, next_sequence):
    result = exchange(host, {"op": "probe", "goal": goal})
    require(result["op"] == "probe" and result["next_sequence"] == next_sequence,
            "Frozen probe changed the experience sequence")
    decision = result["decision"]
    batch.inverse.verify_trace(decision, goal, True)
    return decision


def init(host, job, record):
    meta = {k: record[k] for k in ("cells", "contacts", "graph", "wiring", "quorum")}
    require(exchange(host, init_message(job)) == {"op": "init", "next_sequence": 1, **meta},
            "Unexpected native graph at initialization")


def finish(host, first, job, record):
    histories = []
    for index in range(first, len(job["episodes"])):
        histories.append(send_episode(host, index + 1, job["episodes"][index], record["acquisition"][index]))
    decisions = [probe(host, goal, len(job["episodes"]) + 1) for goal in job["probes"]]
    require(decisions == record["after"], "Final goal probes differ from the published batch")
    return histories, decisions


def uninterrupted(job, record):
    with connection() as host:
        init(host, job, record)
        histories, decisions = finish(host, 0, job, record)
        return histories[MIDPOINT:], decisions


def restarted(job, record, directory):
    checkpoint = directory / "mid.nerva"
    motor_groups = job["motor_groups"]
    with connection() as original:
        init(original, job, record)
        for goal, outcome in zip(job["probes"][:3], record["before"][:3], strict=True):
            require(probe(original, goal, 1) == outcome, "Initial frozen probe differs")
        for index in range(MIDPOINT):
            send_episode(original, index + 1, job["episodes"][index], record["acquisition"][index])
        mid = probe(original, job["probes"][0], MIDPOINT + 1)
        save = {"op": "save", "path": str(checkpoint), "expected_next": MIDPOINT + 1}
        decline(original, {**save, "expected_next": MIDPOINT}, "different experience sequence")
        require(not checkpoint.exists(), "A stale save request created a checkpoint")
        saved = exchange(original, save)
        require(saved["op"] == "save"
                and saved["bytes"] == checkpoint.stat().st_size
                and saved["motor_groups"] == motor_groups
                and saved["completed"] == MIDPOINT
                and saved["next_sequence"] == MIDPOINT + 1
                and saved["time_us"] == 64_000 * MIDPOINT, "Checkpoint metadata differs")
        sha256 = checksum(checkpoint)
        decline(original, save, "exists")
        require(checksum(checkpoint) == sha256, "Duplicate save changed the original file")
        require(not list(directory.glob("*.part")), "An unpublished temporary file remains")

    corrupt = directory / "corrupt.nerva"
    changed = bytearray(checkpoint.read_bytes())
    changed[-1] ^= 1
    corrupt.write_bytes(changed)
    del changed
    truncated = directory / "short.nerva"
    with checkpoint.open("rb") as src:
        truncated.write_bytes(src.read(128))
    symlink = directory / "linked.nerva"
    symlink.symlink_to(checkpoint)
    overlarge = directory / "overlarge.nerva"
    with overlarge.open("wb") as stream:
        stream.truncate(64 * 1024 * 1024 + 1)
    checkpoint.chmod(0o400)

    verify = {"op": "verify", "path": str(checkpoint), "expected_hash": saved["checkpoint_hash"]}
    resume = {"op": "resume", "path": str(checkpoint),
              "motor_groups": motor_groups, "expected_hash": saved["checkpoint_hash"]}
    with connection() as fresh:
        require(exchange(fresh, verify) == {**saved, "op": "verify"}, "Read-only verification differs")
        decline(fresh, {"op": "status"}, "initialize or resume")
        decline(fresh, {**resume, "expected_hash": "0000000000000000"}, "expected hash")
        decline(fresh, {**resume, "motor_groups": {"a": motor_groups["b"], "b": motor_groups["a"]}},
                "motor-port binding")
        for path in (corrupt, truncated):
            decline(fresh, {**resume, "path": str(path)}, "length or checksum")
        decline(fresh, {**verify, "path": str(overlarge)}, "at most 64 MiB")
        require(exchange(fresh, {**verify, "path": str(symlink)})["op"] == "error",
                "A symbolic link was accepted as a checkpoint")
        require(exchange(fresh, resume) == {**saved, "op": "resume"}, "Restored metadata differs")
        decline(fresh, resume, "fresh process")
        decline(fresh, init_message(job), "already initialized")
        replay = {"op": "experience", "sequence": MIDPOINT, "episode": job["episodes"][MIDPOINT]}
        decline(fresh, replay, f"expected experience sequence {MIDPOINT + 1}")
        decline(fresh, {**replay, "sequence": MIDPOINT + 2}, f"expected experience sequence {MIDPOINT + 1}")
        require(probe(fresh, job["probes"][0], MIDPOINT + 1) == mid,
                "Midpoint frozen probe changed across process restart")
        histories, decisions = finish(fresh, MIDPOINT, job, record)
        require(checksum(checkpoint) == sha256, "Read-only resume changed the checkpoint")
    evidence = {k: saved[k] for k in (
        "bytes", "checkpoint_hash", "completed", "next_sequence", "time_us",
        "cells", "contacts", "graph", "wiring",
    )}
    return histories, decisions, {**evidence, "sha256": sha256}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    options = parser.parse_args()
    published = batch.OUT / "observations.json.gz"
    archived = runner.load(published)
    for path, digest in archived["sources"].items():
        require(checksum(LAB / path) == digest, f"Batch source changed {path}")
    record = next(r for r in archived["records"] if (r["seed"], r["arm"]) == CASE)
    training, probes = batch.sources()
    job, _ = batch.request(*CASE, training, probes)
    require(runner.digest(job) == record["request"], "Published history could not be reconstructed")
    binary = checksum(BINARY)
    with TemporaryDirectory(prefix="nerva-durable-checkpoint-") as work, ThreadPoolExecutor(2) as pool:
        comparison = pool.submit(uninterrupted, job, record)
        histories, decisions, evidence = restarted(job, record, Path(work))
        require((histories, decisions) == comparison.result(), "Restart differs from uninterrupted execution")
    require(checksum(BINARY) == binary, "Checkpoint host changed during verification")
    result = {
        "seed": CASE[0],
        "arm": CASE[1],
        "source_sha256": checksum(published),
        "continuation_traces_exact": len(histories),
        "final_goals_exact": len(decisions),
        "midpoint_probe_exact": True,
        **evidence,
    }
    if options.record:
        REPORT.parent.mkdir(exist_ok=True)
        with REPORT.open("x") as stream:
            json.dump(result, stream, sort_keys=True, indent=2)
            stream.write("\n")
    else:
        require(result == runner.load(REPORT), "Recorded checkpoint evidence differs")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
