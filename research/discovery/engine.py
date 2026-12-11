"""Finite experiment selection. Only NERVA's synapses retain evidence."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import subprocess

BACKEND = Path(__file__).resolve().parents[1] / "target/release/examples/coincidence"
BASE = 0.1


class Inconclusive(Exception):
    """The experiment does not justify selecting a program."""

    def __init__(self, message, history=()):
        super().__init__(message)
        self.history = tuple(history)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def present(predictions, observed, weights, frozen=False):
    # Encode signed 16-bit integers independently into fixed time slots.
    request = dict(predicted=[v + 32768 for v in predictions], observed=observed + 32768,
                   weights=weights, frozen=frozen)
    return json.loads(subprocess.check_output([BACKEND], input=json.dumps(request), text=True))


def supported(weights):
    # The final synapse measures the response to an exact sensory copy.
    return [i for i, w in enumerate(weights[:-1]) if w == weights[-1]]


def discover(programs, inputs, predict, observe, *, frozen=False, budget=64):
    """Start with one observation, then minimize remaining pairwise agreement."""
    weights = [BASE] * (len(programs) + 1)
    pool = list(inputs)
    history = []
    active = supported(weights)
    rng = random.Random(20261211)
    checks = 0
    for _ in range(budget):
        def agreement(x):
            votes = Counter(predict(programs[i], x) for i in active)
            return sum(n * n for n in votes.values())

        if not pool:
            break
        chosen = min(pool, key=agreement) if history else pool[0]
        # Consensus is relative to the language. Keep asking new questions
        # even after all surviving programs make the same predictions.
        phase = "discovery"
        if history and agreement(chosen) == len(active) ** 2:
            if checks == 8:
                break
            phase = "challenge"
            chosen = rng.choice(pool)
            checks += 1
        pool.remove(chosen)
        forecasts = [predict(p, chosen) for p in programs]
        prior = active[0]
        result = observe(chosen)
        updated = present(forecasts, result, weights, frozen)
        if updated[-1] <= weights[-1]:
            raise Inconclusive("no synaptic response")
        weights = updated
        active = supported(weights)
        if not active:
            raise Inconclusive("no consistent hypothesis in this language", history)
        history.append(dict(phase=phase, input=chosen, proposed=programs[prior], predicted=forecasts[prior],
                            observed=result, remaining=len(active), selected=programs[active[0]]))
    if not history or (pool and checks < 8):
        raise Inconclusive("unresolved disagreement")
    return dict(catalog=digest(programs), program=programs[active[0]], weights=weights,
                history=history, supported=len(active))


def recall(memory, programs):
    weights = memory["weights"]
    active = supported(weights)
    if (digest(programs) != memory["catalog"] or len(weights) != len(programs) + 1
            or weights[-1] <= BASE or not active
            or digest(programs[active[0]]) != digest(memory["program"])):
        raise ValueError("inconsistent program memory")
    return programs[active[0]]
