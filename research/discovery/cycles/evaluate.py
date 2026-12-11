"""One-way scoring of a frozen run. Do not import from the learner."""
from collections import Counter, deque
import csv
import hashlib
import json
from pathlib import Path
import sys

from . import world
from .operations import CAPACITY, NAMES, Operations
from .protocol import BACKEND, CHECKPOINTS, PERIODS, ROWS, cues, decode, endpoint, pack, reload, unpack


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_frozen(path):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    require(f"{digest}  {path.name}" in path.with_name("SHA256SUMS").read_text().splitlines(),
            "run checksum mismatch")
    header, *records = map(json.loads, data.splitlines())
    return header, records


def load_trials(path, ops):
    header, records = read_frozen(path)
    require(header == dict(library=ops.fingerprint, checkpoints=list(CHECKPOINTS),
                           operators=list(NAMES)), "experiment definition changed")
    require([r["id"] for r in records] == list(range(30)), "missing or repeated machine")
    return records


def compare(target, word, ops):
    """Until the first mismatch both counts are equal, so only one is stored."""
    require(bool(word) and all(type(j) is int and 0 <= j < len(NAMES) for j in word),
            "invalid operation word")
    initial = (0, 0, world.START)
    queue = deque([(initial, [])])
    seen = {initial}
    while queue:
        (i, j, state), xs = queue.popleft()
        for x in range(CAPACITY + 1):
            actual = world.step(target[i], state, x)
            predicted = ops.predict(state, x)[word[j]]
            if actual != predicted:
                return dict(status="wrong", witness=pack(xs + [x]), actual=actual,
                            predicted=predicted, states=len(seen))
            key = ((i + 1) % len(target), (j + 1) % len(word), actual)
            if key not in seen:
                queue.append((key, xs + [x]))
                seen.add(key)
    return dict(status="equivalent", states=len(seen))


def outcome(index, target, arm, n, word, ops):
    ids = [world.STATIONS.index(op) for op in target]
    row = dict(id=index, period=len(target), target=pack(ids), arm=arm, rounds=n,
               word="" if word is None else pack(word), exact=int(ids == word),
               status="abstained", witness="", actual="", predicted="", states=0)
    if word is not None:
        row.update(compare(target, word, ops))
    return row


def symbolic(rows):
    # Independent reference, working solely on sets of consistent operations.
    groups, choice, found = [], None, False
    for p in PERIODS:
        phases = [set.intersection(*rows[k::p]) for k in range(p)]
        groups.extend(sorted(s) for s in phases)
        if all(phases) and not found:
            found = True
            if all(len(s) == 1 for s in phases):
                choice = [next(iter(s)) for s in phases]
    return groups, choice


def audit(index, target, arm, data, ops, circuit):
    require(data["start"] == world.START and len(data["episodes"]) == max(CHECKPOINTS),
            "invalid training history")
    active = arm == "active"
    if active:
        require(sorted(data["order"]) == list(range(ROWS)), "invalid permutation")
    for field in (["programs", "shuffled", "frozen"] if active else ["programs"]):
        require(len(data[field]) == len(CHECKPOINTS), "missing checkpoint")
    weights = fixed = None
    rows = [set(range(len(NAMES))) for _ in range(ROWS)]
    masks = cues() + (cues(data["order"]) if active else [])
    width = len(cues())
    for n, (inputs, outputs) in enumerate(data["episodes"], 1):
        require(len(inputs) == len(outputs) == ROWS, "incomplete measurement")
        state = world.START
        trial = []
        for i, (x, y) in enumerate(zip(unpack(inputs), unpack(outputs))):
            require(x <= 5 and world.step(target[i % len(target)], state, x) == y,
                    "invalid sensor log")
            predictions = ops.predict(state, x)
            rows[i].intersection_update(j for j, v in enumerate(predictions) if v == y)
            trial.append(dict(observed=y, predictions=predictions))
            state = y
        read = n in CHECKPOINTS
        weights, spikes = circuit(dict(weights=weights, trial=trial, frozen=False,
                                      cues=masks if read else []))
        if active:
            fixed, frozen = circuit(dict(weights=fixed, trial=trial, frozen=True,
                                          cues=cues() if read else []))
        if not read:
            continue
        k = CHECKPOINTS.index(n)
        word = data["programs"][k]
        require(decode(spikes[:width]) == word, "program differs on replay")
        groups, reference = symbolic(rows)
        row = outcome(index, target, arm, n, word, ops)
        row.update(same_word=int(word == reference),
                   differing_pools=sum(a != b for a, b in zip(spikes[:width], groups)))
        yield row
        yield outcome(index, target, "symbolic_" + arm, n, reference, ops)
        if active:
            require(decode(spikes[width:]) == data["shuffled"][k] and
                    decode(frozen) == data["frozen"][k], "control differs on replay")
            yield outcome(index, target, "shuffled", n, data["shuffled"][k], ops)
            yield outcome(index, target, "frozen", n, data["frozen"][k], ops)
    saved = reload(data["memory"])
    require(weights == saved, "weights differ on replay")
    after, recovered = circuit(dict(weights=saved, frozen=True, cues=masks))
    require(after == saved and recovered == spikes, "recall failed after restart")


def write_csv(path, rows):
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(directory):
    ops = Operations()
    records = load_trials(directory / "trials.jsonl", ops)
    results = []
    with endpoint([BACKEND]) as circuit:
        for record, target in zip(records, world.machines(), strict=True):
            for arm in ("active", "random"):
                results.extend(audit(record["id"], target, arm, record[arm], ops, circuit))
    summary = []
    for arm in dict.fromkeys(r["arm"] for r in results):
        for n in CHECKPOINTS:
            batch = [r for r in results if r["arm"] == arm and r["rounds"] == n]
            require(len(batch) == len(records), "incomplete results")
            counts = Counter(r["status"] for r in batch)
            summary.append(dict(arm=arm, rounds=n, equivalent=counts["equivalent"],
                                wrong=counts["wrong"], abstained=counts["abstained"],
                                exact=sum(r["exact"] for r in batch),
                                same_word=sum(r["same_word"] for r in batch) if "same_word" in batch[0] else "",
                                differing_pools=sum(r["differing_pools"] for r in batch)
                                if "differing_pools" in batch[0] else ""))
    write_csv(directory / "outcomes.csv", results)
    write_csv(directory / "summary.csv", summary)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
