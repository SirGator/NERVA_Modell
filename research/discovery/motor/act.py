"""Online experiment. No interpreter, hidden words, search or verifier imports."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import random
import sys

from ..cycles.protocol import BACKEND, ROWS, cues, endpoint, pack, reload, store

MOTOR = BACKEND.with_name("motor")
CAPACITIES = (8, 2, 0)
PASSES = 12


def load_projection(path, neurons):
    snapshot = path.read_bytes()
    weights = reload(json.loads(snapshot)["memory"])
    if len(weights) != 16 * 768:
        raise ValueError("incomplete projection")
    banks = [weights[i:i+768] for i in range(0, len(weights), 768)]
    return sha256(snapshot).hexdigest(), neurons(dict(request="load", weights=banks))


def decode(support):
    if not support["periods"]:
        return "inconsistent", None
    if all(len(row) == 1 for row in support["rows"]):
        shortest = support["periods"][0]
        return "agreement", [r[0] for r in support["rows"][:shortest]]
    return "open", None


def learn(index, capacity, measure, circuit, neurons, forecasts):
    rng = random.Random(631100 + index)
    weights, spikes = circuit(dict(weights=None, cues=cues(), frozen=True))
    start = measure([])
    walks = []
    while True:
        support = neurons(dict(request="support", spikes=spikes))
        stop, word = decode(support)
        if stop != "open" or len(walks) == PASSES:
            break
        state = start
        inputs, readings, times = [], [], []
        trial = [None] * ROWS
        for position, active in enumerate(support["rows"]):
            choice = neurons(dict(request="choose", state=state, active=active,
                                  capacity=capacity, offsets=rng.sample(range(6), 6)))
            x = choice["action"]
            inputs.append(x)
            times.extend(choice["times"])
            outcomes = choice["bins"][x]
            if not outcomes:
                raise RuntimeError("no predicted outcome")
            if len(outcomes) == 1:
                readings.append(".")
                state = outcomes[0]
            else:
                y = measure(list(inputs))
                readings.append(pack([y]))
                trial[position] = dict(predictions=forecasts[state][x], observed=y)
                state = y
        weights, spikes = circuit(dict(weights=weights, trial=trial, cues=cues(), frozen=False))
        walks.append([pack(inputs), "".join(readings), b64encode(bytes(times)).decode("ascii")])
    return dict(id=index, start=start, walks=walks, word=word, stop=stop, memory=store(weights))


def run(directory):
    with endpoint([MOTOR]) as neurons, endpoint([BACKEND]) as circuit, \
            endpoint([sys.executable, "-m", "discovery.motor.world"]) as measure:
        fingerprint, forecasts = load_projection(directory / "projection.json", neurons)
        for capacity in CAPACITIES:
            with (directory / f"motor{capacity}.jsonl").open("x") as f:
                print(json.dumps(dict(projection=fingerprint, capacity=capacity)), file=f)
                for index in range(30):
                    def query(xs):
                        return measure([index, xs])
                    data = learn(index, capacity, query, circuit, neurons, forecasts)
                    print(json.dumps(data, separators=(",", ":")), file=f, flush=True)
                    print("recorded", capacity, index + 1, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
