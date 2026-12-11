"""External replay, sensor audit and transfer test of both frozen cohorts."""
from collections import Counter
from itertools import product
from math import prod
from pathlib import Path
import sys

from . import world
from .evaluate import (audit, compare, load_trials, outcome, read_frozen, require,
                       symbolic, write_csv)
from .operations import NAMES, Operations
from .protocol import BACKEND, CHECKPOINTS, PERIODS, ROWS, cues, endpoint, pack, reload, unpack


def batches(root, ops):
    for batch, seed in (("original", world.PLAN), ("replication", world.REPLICATION)):
        header, records = read_frozen(root / "challenges" / (batch + ".jsonl"))
        require(header == dict(batch=batch, library=ops.fingerprint, operators=list(NAMES),
                               fields=["inputs", "prior_state", "observed", "live", "tentative",
                                       "prediction", "unique_shortest"]), "incompatible challenge")
        require([r["id"] for r in records] == list(range(30)), "incomplete challenge")
        baseline = load_trials(root / "results/trials.jsonl", ops) if batch == "original" else records
        for record, prior, target in zip(records, baseline, world.machines(seed), strict=True):
            yield batch, record["id"], target, record["challenge"], prior["active"]


def live(rows):
    groups = []
    for period in PERIODS:
        choices = [set.intersection(*rows[i::period]) for i in range(period)]
        if all(choices):
            groups.append(choices)
    return groups, sum(prod(map(len, g)) for g in groups)


def validate_probe(xs, groups, ops, observed):
    """Check all earlier predictions, independently of the query planner."""
    state = world.START
    for i, x in enumerate(xs):
        forecast = ops.predict(state, x)
        choices = set.union(*(g[i % len(g)] for g in groups))
        values = {forecast[j] for j in choices}
        if i == len(xs) - 1:
            require(len(values) > 1, "uninformative probe")
            require(observed in values, "world outside candidate space")
            return state, forecast
        require(len(values) == 1, "an earlier count was uncertain")
        state = values.pop()
    raise ValueError("empty probe")


def replay(circuit, ops, data, target):
    rows = [set(range(len(NAMES))) for _ in range(ROWS)]
    weights, spikes = circuit(dict(weights=None, cues=cues(), frozen=True))
    require(data["start"] == world.START, "wrong initial state")
    exposures = Counter()
    revisions = changes = 0
    groups, size = live(rows)
    for probe, before, y, total, provisional, expected, proposed in data["trace"]:
        xs = unpack(probe)
        require(0 < len(xs) <= ROWS and max(xs) <= 5, "invalid question")
        require(world.endpoint(target, xs) == y, "corrupt measurement")
        state, forecasts = validate_probe(xs, groups, ops, y)
        require((before, total) == (state, size), "state or size mismatch")
        masks, shortest = symbolic(rows)
        require(masks == spikes and pack(shortest or []) == proposed, "readout mismatch")
        pos = len(xs) - 1
        exposures[pos] += 1
        require(exposures[pos] <= max(CHECKPOINTS), "measurement limit exceeded")
        tentative = [min(s) for s in groups[0]]
        require(pack(tentative) == provisional and
                forecasts[tentative[pos % len(tentative)]] == expected, "wrong prediction")
        changes += int(y != expected)
        revisions += int(y != expected and bool(proposed))
        rows[pos].intersection_update(i for i, v in enumerate(forecasts) if v == y)
        groups, size = live(rows)
        require(size < total, "no progress")
        trial = [None] * ROWS
        trial[pos] = dict(predictions=forecasts, observed=y)
        weights, spikes = circuit(dict(weights=weights, frozen=False, trial=trial, cues=cues()))
    saved = reload(data["memory"])
    require(weights == saved and size == data["remaining"], "final memory mismatch")
    after, recovered = circuit(dict(weights=saved, frozen=True, cues=cues()))
    require(after == saved and recovered == spikes == symbolic(rows)[0], "restart mismatch")
    if data["stop"] == "consensus":
        require(groups and data["word"] == [min(s) for s in groups[0]], "inconsistent choice")
        # Enumeration is confined to the final, post-freeze audit.
        for phases in groups:
            for word in product(*phases):
                require(compare(target, word, ops)["status"] == "equivalent", "false consensus")
    else:
        require(data["word"] is None, "unsafe decision")
    return dict(measurements=len(data["trace"]), symbols=sum((k + 1) * v for k, v in exposures.items()),
                peak=max(exposures.values(), default=0), search_edges=data["search_edges"],
                remaining=size, refuted=changes, refuted_unique_shortest=revisions, stop=data["stop"])


def run(root):
    ops = Operations()
    challenged, baseline = [], []
    symbols = Counter()
    with endpoint([BACKEND]) as circuit:
        for batch, index, target, data, prior in batches(root, ops):
            metrics = replay(circuit, ops, data, target)
            for n in CHECKPOINTS:
                symbols[batch, n] += sum(len(q[0]) for q in data["trace"][:n * ROWS])
            score = outcome(index, target, "challenge", None, data["word"], ops)
            del score["rounds"]
            challenged.append(dict(batch=batch, **score, **metrics))
            for row in audit(index, target, "active", prior, ops, circuit):
                if row["arm"] == "active":
                    baseline.append(dict(batch=batch, **row))
    summary = []
    for batch in ("original", "replication"):
        sample = [r for r in challenged if r["batch"] == batch]
        for n in CHECKPOINTS:
            budget = n * ROWS
            controls = [r for r in baseline if r["batch"] == batch and r["rounds"] == n]
            solved = sum(r["measurements"] <= budget and r["status"] == "equivalent" for r in sample)
            summary.append(dict(batch=batch, budget=budget, solved=solved,
                                active_solved=sum(r["status"] == "equivalent" for r in controls),
                                symbols=symbols[batch, n],
                                active_symbols=len(controls) * n * (ROWS * (ROWS + 1) // 2)))
    write_csv(root / "challenges/outcomes.csv", challenged)
    write_csv(root / "challenges/baseline.csv", baseline)
    write_csv(root / "challenges/budgets.csv", summary)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
