"""Audit the paired motor-capacity study without giving feedback."""
from collections import Counter
import hashlib
from pathlib import Path
from statistics import median
import sys

from ..cycles import world
from ..cycles.evaluate import outcome, read_frozen, require, write_csv
from ..cycles.operations import Operations
from ..cycles.protocol import BACKEND, endpoint
from .act import MOTOR, load_projection
from .sweep import LEVELS, SEEDS
from .verify import audit
from .world import canonical, draw

BUDGETS = (8, 10, 12, 16, 24, 144)


def unseen():
    tasks = draw(capacity=True)
    used = {canonical(w) for group in (world.machines(), world.machines(world.REPLICATION),
                                       draw(), draw(True)) for w in group}
    require(len({canonical(w) for w in tasks} - used) == 30, "duplicate task")
    require(Counter(map(len, tasks)) == {p: 6 for p in range(2, 7)}, "unbalanced cohort")
    for w in tasks:
        require(all(w[i:] + w[:i] != w for i in range(1, len(w))), "nonminimal period")
    return tasks


def records(root, seed, capacity):
    path = root / "capacity" / str(seed) / f"level{capacity}.jsonl"
    header, data = read_frozen(path)
    digest = hashlib.sha256((root / "frozen/projection.json").read_bytes()).hexdigest()
    require(header == dict(projection=digest, seed=seed, capacity=capacity), "wrong header")
    require([d["id"] for d in data] == list(range(30)), "missing or repeated task")
    return data


def normalized(data, capacity):
    # Reverse only the common six-microsecond shift per extra level above six.
    trace = [(xs, before, y, None if delay is None else delay - 6 * (capacity - 6), masks, spikes)
             for xs, before, y, delay, masks, spikes in data["probes"]]
    return dict(data, probes=trace)


def run(root, seed, destination):
    tasks = unseen()
    ops = Operations()
    results, summary = [], []
    with endpoint([MOTOR]) as neurons, endpoint([BACKEND]) as circuit:
        _, tables = load_projection(root / "frozen/projection.json", neurons)
        require(tables == [[list(ops.predict(s, x)) for x in range(6)] for s in range(16)],
                "incompatible forecast memory")
        six = records(root, seed, 6)
        for capacity in LEVELS:
            batch = []
            for target, data, reference in zip(tasks, records(root, seed, capacity), six, strict=True):
                metrics = audit(data, target, capacity, True, neurons, circuit, ops, seed=seed)
                score = outcome(data["id"], target, capacity, None, data["word"], ops)
                del score["arm"], score["rounds"]
                same = int(normalized(data, capacity) == normalized(reference, 6)) if capacity >= 6 else ""
                batch.append(dict(seed=seed, capacity=capacity, **score, **metrics, same_as_six=same))
            results.extend(batch)
            counts = Counter(r["status"] for r in batch)
            budgets = {f"at_{n}": sum(r["status"] == "equivalent" and r["measurements"] <= n
                                     for r in batch) for n in BUDGETS}
            sizes = [r["measurements"] for r in batch]
            summary.append(dict(seed=seed, capacity=capacity, **budgets, exact=sum(r["exact"] for r in batch),
                                wrong=counts["wrong"], abstained=counts["abstained"],
                                least=min(sizes), median=median(sizes), most=max(sizes),
                                measurements=sum(sizes), symbols=sum(r["symbols"] for r in batch),
                                spikes=sum(r["spikes"] for r in batch),
                                same_as_six=sum(r["same_as_six"] for r in batch) if capacity >= 6 else ""))
    write_csv(destination / "outcomes.csv", results)
    write_csv(destination / "summary.csv", summary)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for seed in SEEDS if len(sys.argv) < 3 else [int(sys.argv[2])]:
        run(root, seed, root / "capacity" / str(seed))
