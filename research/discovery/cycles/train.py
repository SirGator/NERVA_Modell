"""Induce operation words using only endpoint observations and local plasticity."""
from collections import Counter
import json
from pathlib import Path
import random
import sys

from .operations import NAMES, Operations
from .protocol import BACKEND, CHECKPOINTS, POSITIONS, ROWS, cues, decode, endpoint, pack, store


def select(rng, operations, options, state):
    def collisions(x):
        values = operations.predict(state, x)
        counts = Counter(values[j] for j in options)
        return sum(n * n for n in counts.values())
    # Random tie breaks allow different states on later steps.
    return min(rng.sample(range(6), 6), key=collisions)


def episode(query, rng, operations, choices, start):
    inputs, observations, trial = [], [], []
    state = start
    for i in range(ROWS):
        x = rng.randrange(6) if choices is None else select(rng, operations, choices[i], state)
        predictions = operations.predict(state, x)
        inputs.append(x)
        # Each query runs from the beginning. No intermediate trace is supplied.
        state = query(inputs)
        trial.append(dict(observed=state, predictions=predictions))
        observations.append(state)
    return trial, [pack(inputs), pack(observations)]


def induce(index, query, circuit, operations, active):
    start = query([])
    rng = random.Random(901000 + index)
    order = list(range(ROWS))
    random.Random(902000 + index).shuffle(order)
    weights = fixed = None
    choices = [range(len(NAMES)) for _ in range(ROWS)]
    data = dict(start=start, episodes=[], programs=[])
    if active:
        data.update(shuffled=[], frozen=[], order=order)
    for n in range(1, max(CHECKPOINTS) + 1):
        measured, log = episode(query, rng, operations, choices if active else None, start)
        data["episodes"].append(log)
        checkpoint = n in CHECKPOINTS
        masks = POSITIONS if active else []
        if checkpoint:
            masks = masks + cues() + (cues(order) if active else [])
        weights, spikes = circuit(dict(weights=weights, trial=measured, frozen=False, cues=masks))
        if active:
            choices, spikes = spikes[:ROWS], spikes[ROWS:]
            fixed, control = circuit(dict(weights=fixed, trial=measured, frozen=True,
                                          cues=cues() if checkpoint else []))
        if checkpoint:
            size = len(cues())
            data["programs"].append(decode(spikes[:size]))
            if active:
                data["shuffled"].append(decode(spikes[size:]))
                data["frozen"].append(decode(control))
    data["memory"] = store(weights)
    return data


def run(output):
    operations = Operations()
    with endpoint([sys.executable, "-m", "discovery.cycles.world"]) as measure, \
            endpoint([BACKEND]) as circuit, output.open("x") as f:
        print(json.dumps(dict(library=operations.fingerprint, checkpoints=CHECKPOINTS,
                              operators=NAMES)), file=f)
        for index in range(30):
            def query(inputs):
                return measure([index, inputs])
            result = {key: induce(index, query, circuit, operations, key == "active")
                      for key in ("active", "random")}
            print(json.dumps(dict(id=index, **result), separators=(",", ":")), file=f, flush=True)
            print("recorded", index + 1, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
