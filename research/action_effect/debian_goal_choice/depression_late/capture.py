"""Reassign the recorded outcomes for blocks 49–96 using the original host."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from ..depression import capture as original

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"


def cases():
    sensors = original.base.canonical_triplet()[1]
    opposite = {"a": "b", "b": "a", "wait": "wait"}
    for seed, arm, mode, request in original.cases():
        if arm != "chronological":
            continue
        job = request["job"]
        ports = {tuple(p): key for key, p in job["motor_groups"].items()} | {(): "wait"}
        episodes = job["episodes"].copy()
        for block in range(48, 96):
            for i in range(3 * block, 3 * block + 3):
                label = ports[tuple(episodes[i]["motor_ports"])]
                pulses = sensors[opposite[label]]["pulses"]
                episodes[i] = {**episodes[i], "pulses": pulses}
            span = slice(3 * block, 3 * block + 3)
            require(Counter(runner.encode(e["pulses"]) for e in episodes[span]) ==
                    Counter(runner.encode(e["pulses"]) for e in job["episodes"][span]),
                    "changed sensor dose")
        yield seed, "late", mode, {**request, "job": {**job, "episodes": episodes}}


def sources():
    return original.sources() | {
        str(path.relative_to(original.LAB)): checksum(path)
        for path in (original.ARCHIVE, HERE / "PLAN.md", Path(__file__), Path(original.__file__))
    }


def run():
    binary = checksum(original.BINARY)
    metadata = sources()
    with ThreadPoolExecutor(max_workers=3) as pool:
        records = list(pool.map(original.measure, cases()))
    require(metadata == sources() and binary == checksum(original.BINARY), "changed source")
    return {"sources": metadata, "binary": binary, "records": records}


if __name__ == "__main__":
    RESULTS.mkdir()
    runner.save(ARCHIVE, run())
