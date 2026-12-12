"""Offline audit. Access to targets and operator implementations begins here."""
from base64 import b64decode
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
from statistics import median
import sys

from ..cycles import world
from ..cycles.assess import live, replay
from ..cycles.evaluate import outcome, read_frozen, require, symbolic, write_csv
from ..cycles.operations import NAMES, Operations
from ..cycles.protocol import BACKEND, CHECKPOINTS, ROWS, cues, endpoint, reload, unpack
from .act import CAPACITIES, MOTOR, PASSES, load_projection
from .world import canonical, draw


def targets():
    tasks = draw()
    old = {canonical(w) for seed in (world.PLAN, world.REPLICATION) for w in world.machines(seed)}
    require(Counter(map(len, tasks)) == {p: 6 for p in range(2, 7)}, "unbalanced tasks")
    require(len({canonical(w) for w in tasks} - old) == 30, "reused word or rotation")
    for w in tasks:
        require(all(w[i:] + w[:i] != w for i in range(1, len(w))), "nonminimal period")
    return tasks


def cases(directory, ops):
    projection = directory / "projection.json"
    h = hashlib.sha256(projection.read_bytes()).hexdigest()
    require(f"{h}  projection.json" in (directory / "SHA256SUMS").read_text().splitlines(),
            "projection checksum mismatch")
    require(json.loads(projection.read_text())["library"] == ops.fingerprint, "wrong library")
    for capacity in (*CAPACITIES, None):
        arm = "planner" if capacity is None else f"motor{capacity}"
        header, data = read_frozen(directory / f"{arm}.jsonl")
        expected = (dict(library=ops.fingerprint) if capacity is None
                    else dict(projection=h, capacity=capacity))
        require(header == expected and [r["id"] for r in data] == list(range(30)),
                "unexpected header, missing or repeated task")
        yield arm, capacity, data


def support(rows, spikes, neurons):
    expected, _ = symbolic(rows)
    require(spikes == expected, "operation memory mismatch")
    groups, remaining = live(rows)
    require(groups, "no viable family in the controlled world")
    choices = [sorted(set.union(*(g[i % len(g)] for g in groups))) for i in range(ROWS)]
    read = neurons(dict(request="support", spikes=spikes))
    require(read == dict(rows=choices, periods=list(map(len, groups))), "period gate mismatch")
    word = None
    if all(len(row) == 1 for row in choices):
        word = [row[0] for row in choices[:len(groups[0])]]
    return choices, word, remaining


def audit_walks(data, target, capacity, circuit, neurons, ops):
    rng = random.Random(631100 + data["id"])
    rows = [set(range(len(NAMES))) for _ in range(ROWS)]
    weights, spikes = circuit(dict(weights=None, cues=cues(), frozen=True))
    require(data["start"] == world.START and 1 <= len(data["walks"]) <= PASSES, "wrong start")
    measurements = symbols = attempts = informative = available = maximal = empty = 0
    for inputs, readings, encoded in data["walks"]:
        options, previous, _ = support(rows, spikes, neurons)
        require(previous is None, "continued after agreement")
        xs = unpack(inputs)
        raw = b64decode(encoded, validate=True)
        require(len(raw) == 6 * ROWS and len(xs) == len(readings) == ROWS and max(xs) <= 5,
                "invalid trajectory")
        state = world.START
        trial = [None] * ROWS
        for i, (x, sensor, active) in enumerate(zip(xs, readings, options)):
            # An independent set-based reference, used only during audit.
            bins = [{ops.predict(state, j)[op] for op in active} for j in range(6)]
            distinct = list(map(len, bins))
            offsets = rng.sample(range(6), 6)
            latency = [10 + r + 6 * max(0, capacity - n) for r, n in zip(offsets, distinct)]
            require(list(raw[6*i:6*i+6]) == latency, "motor latency mismatch")
            require(latency[x] == min(latency), "wrong motor won")
            attempts += 1
            informative += int(distinct[x] > 1)
            available += int(max(distinct) > 1)
            maximal += int(distinct[x] == max(distinct))
            y = world.endpoint(target, xs[:i + 1])
            require(y in bins[x], "lost target")
            if distinct[x] == 1:
                require(sensor == ".", "queried a unanimous transition")
            else:
                require(sensor == format(y, "x"), "wrong endpoint reading")
                measurements += 1
                symbols += i + 1
                forecast = ops.predict(state, x)
                rows[i].intersection_update(op for op, value in enumerate(forecast) if value == y)
                trial[i] = dict(predictions=forecast, observed=y)
            state = y
        empty += int(all(item is None for item in trial))
        weights, spikes = circuit(dict(weights=weights, trial=trial, cues=cues(), frozen=False))
    saved = reload(data["memory"])
    after, recovered = circuit(dict(weights=saved, frozen=True, cues=cues()))
    require(weights == saved == after and recovered == spikes, "memory replay failed")
    _, final, remaining = support(rows, recovered, neurons)
    require(final == data["word"], "output does not follow from weights")
    require(data["stop"] == ("agreement" if final else "open"), "invalid stop")
    require(final or len(data["walks"]) == PASSES, "early abstention")
    return dict(measurements=measurements, symbols=symbols, remaining=remaining, attempts=attempts,
                informative=informative, available=available, maximal=maximal, empty=empty)


def run(directory):
    ops = Operations()
    tasks = targets()
    results, summary = [], []
    with endpoint([BACKEND]) as circuit, endpoint([MOTOR]) as neurons:
        _, tables = load_projection(directory / "projection.json", neurons)
        expected = [[list(ops.predict(s, x)) for x in range(6)] for s in range(16)]
        require(tables == expected, "incorrect projection after restart")
        for arm, capacity, records in cases(directory, ops):
            batch = []
            for data, target in zip(records, tasks, strict=True):
                if capacity is None:
                    check = replay(circuit, ops, data, target)
                    metrics = {k: check[k] for k in ("measurements", "symbols", "remaining")}
                else:
                    metrics = audit_walks(data, target, capacity, circuit, neurons, ops)
                score = outcome(data["id"], target, arm, len(data.get("walks", [])) or "",
                                data["word"], ops)
                batch.append(dict(**score, **metrics))
            results.extend(batch)
            counts = Counter(r["status"] for r in batch)
            budgets = {f"at_{n*ROWS}": sum(r["status"] == "equivalent" and r["measurements"] <= n*ROWS
                                        for r in batch) for n in CHECKPOINTS}
            totals = {k: sum(r[k] for r in batch) if k in batch[0] else "" for k in
                      ("measurements", "symbols", "attempts", "informative", "available", "maximal", "empty")}
            summary.append(dict(arm=arm, **budgets, exact=sum(r["exact"] for r in batch),
                                wrong=counts["wrong"], abstained=counts["abstained"],
                                median=median(r["measurements"] for r in batch), **totals))
    write_csv(directory.parent / "outcomes.csv", results)
    write_csv(directory.parent / "summary.csv", summary)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
