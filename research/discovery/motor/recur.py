"""Interrogate endpoint machines via recurrent sensory predictions alone."""
import json
from pathlib import Path
import random
import sys

from ..cycles.protocol import BACKEND, ROWS, cues, endpoint, pack, store
from .act import MOTOR, PASSES, decode, learn as local, load_projection

ARMS = {"loop8": (8, True), "loop2": (2, True), "cut": (8, False)}
GROUPS = ("original", "replication")


def learn(index, capacity, connected, measure, circuit, neurons, forecasts, *, seed=631100):
    rng = random.Random(seed + index)
    weights, spikes = circuit(dict(weights=None, cues=cues(), frozen=True))
    start = measure([])
    probes = []
    uses = [0] * ROWS
    while True:
        support = neurons(dict(request="support", spikes=spikes))
        stop, word = decode(support)
        if stop != "open":
            break
        probe = neurons(dict(request="probe", start=start, rows=support["rows"], capacity=capacity,
                             offsets=rng.sample(range(6), 6), connected=connected))
        xs = probe["inputs"]
        before = probe["prior"]
        row = [pack(xs), before, None, probe["latency"], probe["states"], probe["spikes"]]
        probes.append(row)
        if not xs:
            stop = "silent"
            break
        pos = len(xs) - 1
        if uses[pos] == PASSES:
            stop = "limit"
            break
        y = measure(xs)
        row[2] = y
        trial = [None] * ROWS
        trial[pos] = dict(predictions=forecasts[before][xs[-1]], observed=y)
        weights, spikes = circuit(dict(weights=weights, trial=trial, cues=cues(), frozen=False))
        uses[pos] += 1
    return dict(id=index, start=start, probes=probes, word=word, stop=stop, memory=store(weights))


def run(projection, directory):
    with endpoint([MOTOR]) as neurons, endpoint([BACKEND]) as circuit:
        fingerprint, forecasts = load_projection(projection, neurons)
        for group in GROUPS:
            command = [sys.executable, "-m", "discovery.motor.world"]
            folder = directory / group
            folder.mkdir()
            arms = list(ARMS)
            if group == "replication":
                command.append("--replication")
                arms.append("motor8")
            with endpoint(command) as measure:
                for arm in arms:
                    header = dict(projection=fingerprint, group=group, arm=arm)
                    with (folder / f"{arm}.jsonl").open("x") as f:
                        print(json.dumps(header), file=f)
                        for i in range(30):
                            def query(xs):
                                return measure([i, xs])
                            if arm == "motor8":
                                result = local(i, 8, query, circuit, neurons, forecasts)
                            else:
                                result = learn(i, *ARMS[arm], query, circuit, neurons, forecasts)
                            print(json.dumps(result, separators=(",", ":")), file=f, flush=True)
                        print("recorded", group, arm, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
