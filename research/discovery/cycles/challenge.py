"""Find an endpoint experiment that can refute a live program.

All inference uses predictions of the recalled operators. Neither the world
implementation nor the external evaluator is imported.
"""
from collections import Counter
import json
from math import lcm, prod
from pathlib import Path
import sys

from .operations import CAPACITY, NAMES, Operations
from .protocol import BACKEND, CHECKPOINTS, PERIODS, ROWS, cues, decode, endpoint, pack, store
from .train import induce


def families(spikes):
    """Factorized operation choices. One product per supported period."""
    options = {}
    offset = 0
    for p in PERIODS:
        phases = spikes[offset:offset + p]
        if len(phases) == p and all(phases):
            options[p] = phases
        offset += p
    if offset != len(spikes):
        raise ValueError("incomplete phase vector")
    return options


def count(options):
    return sum(prod(map(len, phases)) for phases in options.values())


def representative(options):
    return [phase[0] for phase in options[min(options)]]


def question(options, ops, start, *, full=False):
    """Search to the first disagreement. Earlier states are unanimous.

    At equal depth prefer a balanced split, counting words without generating
    them. At greater depth only clock and current count affect the future.
    """
    if not options:
        raise ValueError("cannot query an empty hypothesis space")
    modulus = lcm(*options)
    alphabet = range(CAPACITY + 1 if full else 6)
    frontier = {start: ()}
    seen = {(0, start)}
    depth = work = 0
    while frontier and (full or depth < ROWS):
        votes = Counter()
        for p, phases in options.items():
            phase = phases[depth % p]
            occurrences = prod(map(len, phases)) // len(phase)
            for op in phase:
                votes[op] += occurrences
        best = None
        following = {}
        for state, path in frontier.items():
            for x in alphabet:
                work += 1
                predictions = ops.predict(state, x)
                histogram = Counter()
                for op, multiplicity in votes.items():
                    histogram[predictions[op]] += multiplicity
                if len(histogram) > 1:
                    candidate = (sum(v * v for v in histogram.values()), path + (x,), state)
                    if best is None or candidate < best:
                        best = candidate
                else:
                    y = next(iter(histogram))
                    key = ((depth + 1) % modulus, y)
                    if key not in seen:
                        seen.add(key)
                        following[y] = path + (x,)
        if best is not None:
            return (list(best[1]), best[2]), work
        frontier = following
        depth += 1
    return None, work


FIELDS = ["inputs", "prior_state", "observed", "live", "tentative", "prediction", "unique_shortest"]


def learn(query, circuit, ops):
    start = query([])
    weights, spikes = circuit(dict(weights=None, cues=cues(), frozen=True))
    exposures = [0] * ROWS
    trace = []
    work = 0
    word = None
    while True:
        options = families(spikes)
        remaining = count(options)
        if trace and remaining >= trace[-1][3]:
            raise RuntimeError("separating probe failed to reduce the live family")
        if not remaining:
            stop = "inconsistent"
            break
        probe, effort = question(options, ops, start)
        work += effort
        if probe is None:
            # No access to measurements outside the training domain.
            probe, effort = question(options, ops, start, full=True)
            work += effort
            if probe is None:
                word = representative(options)
                stop = "consensus"
            else:
                stop = "ambiguous"
            break
        xs, state = probe
        position = len(xs) - 1
        if exposures[position] >= max(CHECKPOINTS):
            stop = "capacity"
            break
        proposal = representative(options)
        predictions = ops.predict(state, xs[-1])
        forecast = predictions[proposal[position % len(proposal)]]
        observation = query(xs)
        trace.append([pack(xs), state, observation, remaining, pack(proposal),
                      forecast, pack(decode(spikes) or [])])
        trial = [None] * ROWS
        trial[position] = dict(predictions=predictions, observed=observation)
        weights, spikes = circuit(dict(weights=weights, trial=trial, cues=cues(), frozen=False))
        exposures[position] += 1
    return dict(start=start, trace=trace, stop=stop, word=word, remaining=remaining,
                search_edges=work, memory=store(weights))


def run(directory):
    ops = Operations()
    with endpoint([BACKEND]) as circuit:
        for batch in ("original", "replication"):
            command = [sys.executable, "-m", "discovery.cycles.world"]
            if batch == "replication":
                command.append("--replication")
            with endpoint(command) as measure, (directory / (batch + ".jsonl")).open("x") as f:
                print(json.dumps(dict(batch=batch, library=ops.fingerprint, fields=FIELDS,
                                      operators=NAMES)), file=f)
                for index in range(30):
                    def query(xs):
                        return measure([index, xs])
                    result = dict(id=index, challenge=learn(query, circuit, ops))
                    if batch == "replication":
                        result["active"] = induce(index, query, circuit, ops, True)
                    print(json.dumps(result, separators=(",", ":")), file=f, flush=True)
                    print(batch, index + 1, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
