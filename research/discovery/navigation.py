"""Learn a transition from observed key presses. The goal is absent during fitting."""
from itertools import product

from .engine import discover
from .language import sequence

KEYS = ("a", "d")
WIDTH = 7


def candidates():
    # A key may jump to a fixed position, stay put or shift by any visible offset.
    actions = [("set", i) for i in range(WIDTH)]
    actions += [("shift", d) for d in range(1 - WIDTH, WIDTH)]
    return list(product(actions, repeat=len(KEYS)))


def predict(program, event):
    x, key = event
    op, n = program[KEYS.index(key)]
    if op == "set":
        return n
    return min(WIDTH - 1, max(0, x + n))


def fit(transitions):
    observations = {}
    for x, key, successor in transitions:
        if observations.setdefault((x, key), successor) != successor:
            raise ValueError("contradictory observation")
    return discover(candidates(), observations, predict, observations.__getitem__)


def choose(program, algorithm, x, goal):
    forecasts = [predict(program, (x, key)) for key in KEYS]
    # The experimenter specifies closeness as the objective. Only the two
    # already learned programs take part in readout, with plasticity off.
    values = [-abs(forecast - goal) for forecast in forecasts]
    best = sequence(algorithm, values)
    if values.count(best) != 1:
        raise ValueError("ambiguous action")
    return KEYS[values.index(best)], forecasts
