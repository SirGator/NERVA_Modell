"""Reconstruct the first distinguishing depth after sealing both runs."""
from collections import Counter
from pathlib import Path
import random
from statistics import median
import sys

from ..cycles import world
from ..cycles.assess import live, replay
from ..cycles.evaluate import outcome, read_frozen, require, write_csv
from ..cycles.operations import NAMES, Operations
from ..cycles.protocol import BACKEND, ROWS, cues, endpoint, reload, unpack
from .act import MOTOR, PASSES, load_projection
from .evaluate import audit_walks, cases, support, targets
from .recur import ARMS, GROUPS
from .world import canonical, draw


def layer_check(options, ops, offsets, capacity, connected):
    """No simulator or actuator calls. Reconstruct states as mathematical sets."""
    states = {world.START}
    masks = []
    spikes = 0
    winner = None
    for active in options:
        masks.append(sum(1 << s for s in states))
        if not states:
            break
        following, races = set(), []
        for s in states:
            # One context and one gate per live operation.
            spikes += 1 + len(active)
            for x in range(6):
                bins = {ops.predict(s, x)[j] for j in active}
                spikes += len(bins)
                if connected:
                    following.update(bins)
                if len(bins) >= 2:
                    spikes += 1
                    races.append((10 + offsets[x] + 6 * max(0, capacity - len(bins)), s, x))
        states = following
        if races:
            winner = min(races)
            break
    # Delayed pulses still in flight when phase cues cease.
    return winner, masks, spikes + len(states)


def validate_probe(probe, options, ops, offsets, capacity, connected):
    encoded, before, y, delay, states, spikes = probe
    winner, masks, total = layer_check(options, ops, offsets, capacity, connected)
    require(masks == states, "wrong recurrent reachability")
    require(spikes == total, f"wrong spike count {spikes} vs {total}")
    if winner is None:
        require(not encoded and before is None and y is None and delay is None,
                "unexpected winner")
        return []
    xs = unpack(encoded)
    require(len(xs) == len(masks) and max(xs) <= 5, "invalid or nonminimal probe")
    require((delay, before, xs[-1]) == winner, "wrong winning motor or latency")
    state = world.START
    for i, x in enumerate(xs[:-1]):
        outcomes = {ops.predict(state, x)[j] for j in options[i]}
        require(len(outcomes) == 1, "an ambiguous step preceded the first spike")
        state = outcomes.pop()
    require(state == before, "the recorded path cannot reach the firing state")
    return xs


def audit(data, target, capacity, connected, neurons, circuit, ops, *, seed=631100):
    require(data["start"] == world.START, "wrong start state")
    rng = random.Random(seed + data["id"])
    rows = [set(range(len(NAMES))) for _ in range(ROWS)]
    weights, spikes = circuit(dict(weights=None, cues=cues(), frozen=True))
    uses = Counter()
    ticks = fired = 0
    terminal = None
    for probe in data["probes"]:
        options, previous, size = support(rows, spikes, neurons)
        require(terminal is None and previous is None, "probe after termination")
        xs = validate_probe(probe, options, ops, rng.sample(range(6), 6), capacity, connected)
        ticks += len(probe[4])
        fired += probe[5]
        if not xs or uses[len(xs)] == PASSES:
            terminal = "silent" if not xs else "limit"
            require(probe[2] is None, "measurement after stop")
            continue
        uses[len(xs)] += 1
        y = world.endpoint(target, xs)
        require(y == probe[2], "wrong observed endpoint")
        forecast = ops.predict(probe[1], xs[-1])
        rows[len(xs)-1].intersection_update(j for j, v in enumerate(forecast) if v == y)
        require(0 < live(rows)[1] < size, "no informative progress")
        trial = [None] * ROWS
        trial[len(xs)-1] = dict(predictions=forecast, observed=y)
        weights, spikes = circuit(dict(weights=weights, trial=trial, cues=cues(), frozen=False))
    saved = reload(data["memory"])
    after, recovered = circuit(dict(weights=saved, frozen=True, cues=cues()))
    require(weights == saved == after and recovered == spikes, "corrupt memory")
    _, word, remaining = support(rows, recovered, neurons)
    require(word == data["word"] and (word or terminal), "unjustified output")
    require(data["stop"] == (terminal or "agreement"), "invalid stop")
    return dict(measurements=sum(uses.values()), symbols=sum(k * n for k, n in uses.items()),
                peak=max(uses.values(), default=0), remaining=remaining, ticks=ticks, spikes=fired)


def samples(root, ops, fingerprint):
    base = {arm: data for arm, _, data in cases(root / "frozen", ops)}
    original = targets()
    replication = draw(True)
    known = {canonical(w) for w in original}
    known.update(canonical(w) for seed in (world.PLAN, world.REPLICATION) for w in world.machines(seed))
    require(len(set(map(canonical, replication)) - known) == 30, "duplicate replication cycle")
    require(Counter(map(len, replication)) == {p: 6 for p in range(2, 7)}, "unbalanced cohort")
    for group, tasks in zip(GROUPS, (original, replication), strict=True):
        folder = root / "recurrent" / group
        for arm in (*ARMS, "motor8", "planner"):
            if group == "original" and arm in base:
                records = base[arm]
            else:
                header, records = read_frozen(folder / (arm + ".jsonl"))
                expected = (dict(library=ops.fingerprint) if arm == "planner"
                            else dict(projection=fingerprint, group=group, arm=arm))
                require(header == expected, "wrong study or projection")
            require([r["id"] for r in records] == list(range(30)), "missing or repeated task")
            yield group, arm, tasks, records


def run(root):
    ops = Operations()
    results, summary = [], []
    with endpoint([MOTOR]) as neurons, endpoint([BACKEND]) as circuit:
        fingerprint, tables = load_projection(root / "frozen/projection.json", neurons)
        require(tables == [[list(ops.predict(s, x)) for x in range(6)] for s in range(16)],
                "failed operator recall")
        for group, arm, tasks, records in samples(root, ops, fingerprint):
            batch = []
            for target, data in zip(tasks, records, strict=True):
                if arm in ARMS:
                    metrics = audit(data, target, *ARMS[arm], neurons, circuit, ops)
                else:
                    check = (replay(circuit, ops, data, target) if arm == "planner"
                             else audit_walks(data, target, 8, circuit, neurons, ops))
                    metrics = {k: check[k] for k in ("measurements", "symbols", "remaining")}
                row = outcome(data["id"], target, arm, None, data["word"], ops)
                del row["rounds"]
                batch.append(dict(group=group, **row, stop=data["stop"], **metrics))
            results.extend(batch)
            counts = Counter(r["status"] for r in batch)
            budgets = {f"at_{n}": sum(r["status"] == "equivalent" and r["measurements"] <= n
                                     for r in batch) for n in (12, 24, 48, 96, 144)}
            sums = {k: sum(r[k] for r in batch) if k in batch[0] else ""
                    for k in ("measurements", "symbols", "ticks", "spikes")}
            lengths = [r["measurements"] for r in batch]
            summary.append(dict(group=group, arm=arm, **budgets, exact=sum(r["exact"] for r in batch),
                                wrong=counts["wrong"], abstained=counts["abstained"],
                                least=min(lengths), median=median(lengths), most=max(lengths), **sums))
    write_csv(root / "recurrent/outcomes.csv", results)
    write_csv(root / "recurrent/summary.csv", summary)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
