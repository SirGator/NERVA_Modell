"""Incremental induction. No world, test-set or verifier imports."""
from collections import Counter
import json
import subprocess

from ..engine import BACKEND, BASE, Inconclusive, digest, present

MAX_EXAMPLES = 64
MAX_TERMS = 16383


def read(weights, previous):
    """The read-only spiking circuit alone decides which terms remain active."""
    payload = json.dumps(dict(weights=weights, previous=previous))
    return json.loads(subprocess.check_output([BACKEND, "--recall"], input=payload, text=True))


def encode(weights):
    # Repeated weights are common. Store the exact values, not rounded scores.
    palette = sorted(set(weights))
    table = {v: i for i, v in enumerate(palette)}
    return {"levels": palette, "cells": [table[w] for w in weights]}


def decode(state):
    levels = state["levels"]
    return [levels[i] for i in state["cells"]]


def layer(space, depth):
    if not 0 <= depth <= space.max_depth:
        raise Inconclusive("growth exceeds the finite grammar budget")
    programs = space.layer(depth)
    if not 0 < len(programs) <= MAX_TERMS:
        raise Inconclusive("expression layer exceeds the circuit capacity")
    return programs


def restore(space, saved):
    if (saved["version"] != 1 or not 1 <= len(saved["records"]) <= MAX_EXAMPLES
            or not 0 <= saved["depth"] <= space.max_depth
            or digest(saved["records"]) != saved["evidence"]):
        raise ValueError("invalid session")
    programs = layer(space, saved["depth"])
    if saved["catalog"] != digest(programs) or len(saved["network"]["cells"]) != len(programs) + 1:
        raise ValueError("incompatible expressions")
    if any(not isinstance(i, int) or i < 0 or i >= len(saved["network"]["levels"])
           for i in saved["network"]["cells"]):
        raise ValueError("invalid level index")
    weights = decode(saved["network"])
    active = read(weights, saved["previous"])
    if not active or digest(programs[active[0]]) != digest(saved["selected"]):
        raise ValueError("stored program does not match the readout")
    return programs, weights, active


def recall(space, saved):
    programs, _, active = restore(space, saved)
    return programs[active[0]]


def learn(space, inputs, observe, prior=None, *, limit=3, frozen=False):
    """A contradiction can trigger synthesis from simpler expressions.

    Each new expression is exposed to *all* stored observations. Previously
    rejected expressions can never recover under deterministic observations.
    """
    if prior is None:
        depth, records, expansions = 0, [], []
        programs = layer(space, depth)
        weights = [BASE] * (len(programs) + 1)
        active = list(range(len(programs)))
    else:
        programs, weights, active = restore(space, prior)
        if prior["depth"] > limit:
            raise Inconclusive("prior depth exceeds growth limit")
        depth = prior["depth"]
        records = list(prior["records"])
        expansions = list(prior["expansions"])
    seen = {digest(row["input"]) for row in records}
    pool = {digest(x): x for x in inputs if digest(x) not in seen}
    if not pool:
        raise Inconclusive("no new experiments")
    if len(pool) + len(records) > MAX_EXAMPLES:
        raise Inconclusive("observation budget exhausted")

    def predictions(x):
        return [space.evaluate(programs[i], x) for i in active]

    def collision(x):
        return sum(n * n for n in Counter(predictions(x)).values())

    def stimulate(values, observation):
        if not all(isinstance(v, int) and -32768 <= v < 32768 for v in [*values, observation]):
            raise Inconclusive("observation outside the sensory range")
        result = present(values, observation, weights, frozen)
        if result[-1] <= weights[-1]:
            raise Inconclusive("no synaptic response")
        return result

    while pool:
        # Act on disagreement first, but still test the whole offered domain.
        x = min(pool.values(), key=collision)
        del pool[digest(x)]
        forecasts = [space.evaluate(p, x) for p in programs]
        row = dict(input=x, proposed=programs[active[0]], predicted=forecasts[active[0]],
                   alternatives=len(set(predictions(x))))
        row["observed"] = observe(x)
        records.append(row)
        previous = weights[-1]
        weights = stimulate(forecasts, row["observed"])
        active = read(weights, previous)
        while not active:
            if depth >= limit:
                raise Inconclusive("no hypothesis fits within the growth limit", records)
            depth += 1
            programs = layer(space, depth)
            weights = [BASE] * (len(programs) + 1)
            for past in records:
                previous = weights[-1]
                replay = [space.evaluate(p, past["input"]) for p in programs]
                weights = stimulate(replay, past["observed"])
            active = read(weights, previous)
            expansions.append(dict(after=len(records), depth=depth, generated=len(programs),
                                   survivors=len(active)))
        row.update(depth=depth, selected=programs[active[0]], survivors=len(active))
    return dict(version=1, depth=depth, catalog=digest(programs), network=encode(weights),
                evidence=digest(records),
                previous=previous, selected=programs[active[0]], records=records,
                expansions=expansions)


def infer(space, saved, x):
    """Do not resolve a disagreement by taking the first catalog entry."""
    programs, _, active = restore(space, saved)
    values = {space.evaluate(programs[i], x) for i in active}
    if len(values) != 1:
        raise Inconclusive("live alternatives disagree on the requested input")
    return values.pop()


def investigate(space, saved, settings, observe):
    """Spend observations only on disagreements, using no labels from the test set."""
    pool = {digest(x): x for x in settings}
    for row in saved["records"]:
        pool.pop(digest(row["input"]), None)
    while pool:
        programs, _, active = restore(space, saved)

        def collision(x):
            votes = Counter(space.evaluate(programs[i], x) for i in active)
            return sum(n * n for n in votes.values())

        chosen = min(pool.values(), key=collision)
        if collision(chosen) == len(active) ** 2:
            break
        del pool[digest(chosen)]
        saved = learn(space, [chosen], observe, saved)
    return saved


def extend_lists(saved):
    """Probe longer prefixes and translate each past list one unit both ways."""
    prefixes = [tuple(row["input"]) for row in saved["records"]]
    symbols = sorted({item for prefix in prefixes for item in prefix})
    return ([prefix + (item,) for prefix in prefixes for item in symbols]
            + [tuple(v + offset for v in prefix) for prefix in prefixes for offset in (-1, 1)])
