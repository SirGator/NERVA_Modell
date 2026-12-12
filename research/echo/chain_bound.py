"""Check Research.MotorChain on frozen E5 records, including every idle slot."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import subprocess

from observatory import journal
from .audit import require
from .margin import exact
from .run import BINARY, KEYS
from .sequence_audit import (BLOCKS, COPY, FROZEN, LENGTHS, PRACTICE_ROWS, REPEATS, SLOTS,
                             START, THRESHOLD, WINDOW, check_port, select)

PORTS = range(len(KEYS))
BOUNDARY = START + PRACTICE_ROWS//2 * WINDOW


def radius(base, target):
    """Supremum of the admissible component error, negative on a failed inequality."""
    if target is None:
        return exact(THRESHOLD) - max(base)
    runner_up = max(v for p, v in enumerate(base) if p != target)
    return min(base[target] - exact(THRESHOLD), Fraction(base[target] - runner_up, 2))


def margin(base, target, epsilon):
    """Lean's margin permits equality only when no key is required."""
    limit = radius(base, target)
    return epsilon <= limit if target is None else epsilon < limit


def practiced(rows, table):
    """Recover the successor relation from physical practice copies alone."""
    require(len(rows) == PRACTICE_ROWS, "missing practice rows")
    pairs = []
    for i, row in enumerate(rows):
        trial, slot = divmod(i, 2)
        require((row["phase"], row["trial"], row["slot"]) == ("practice", trial, slot),
                "practice order")
        port = row["copy"]
        require(type(port) is int and port in PORTS and row["sent"] == table[port], "practice copy")
        check_port(row["port"], port, "practice output")
        if slot:
            pairs.append((rows[i-1]["copy"], port))
    n = len(KEYS) - len(LENGTHS)
    require(len(set(pairs)) == n and all(len(set(pairs[i:i+n])) == n
            for i in range(0, n*REPEATS, n)), "practice repetitions")
    successor = dict(pairs)
    require(len(successor) == len(set(successor.values())) == n, "ambiguous practice")
    lengths = []
    for p in set(PORTS) - set(successor.values()):
        length = 1
        while p in successor:  # no incoming edge to a start, no merges
            p = successor[p]
            length += 1
        lengths.append(length)
    require(sorted(lengths) == list(LENGTHS), "practice chain lengths")
    return successor


def projection(graph, successor):
    require(graph["next"] == BOUNDARY, "wrong checkpoint boundary")
    visual = [{} for _ in PORTS]
    feedback = {p: [Fraction() for _ in PORTS] for p in (*PORTS, None)}
    counts = [0 for _ in PORTS]
    anchors, routes = set(), set()
    for source, target, value, plastic, delay in graph["edges"]:
        weight = exact(value)
        require(type(source) is type(target) is int and type(plastic) is bool and 0 <= source < COPY+len(KEYS)
                and target in PORTS and delay == 10 and 0 <= weight <= 1, "invalid projection")
        if plastic:
            counts[target] += 1
        if source < COPY:
            require(plastic and source not in visual[target], "invalid visual edge")
            visual[target][source] = weight
        else:
            p = source - COPY
            if plastic:
                require((p, target) not in routes, "duplicate copy edge")
                routes.add((p, target))
            else:
                require(p == target and p not in anchors and weight == exact(0.1), "invalid anchor")
                anchors.add(p)
            feedback[p][target] += weight
    require(anchors == set(PORTS), "missing anchor")
    require(routes == set(successor.items()), "copy edges differ from practiced pairs")
    return visual, feedback, counts


def reference(net, slot, previous, visual, feedback):
    """At +10 us the delayed image of a copied key has not yet arrived."""
    active = set(net["active"])
    require(len(active) == len(net["active"]) <= 80 and all(0 <= i < COPY for i in active),
            "invalid sensory set")
    start = net["start"]
    if previous is None:
        require(not slot or not active, "stimulus during rest")
        spikes = [[start, i] for i in active]
    else:
        spikes = [[start, COPY + previous]] + [[start + 8000, i] for i in active]
    require(sorted(net["spikes"]) == sorted(spikes), "unexpected test spikes")
    if slot:
        return feedback[previous]
    return [sum((weights[i] for i in active.intersection(weights)), Fraction()) for weights in visual]


def measure(probes, table, successor, visual, feedback, counts):
    require(len(probes) == len(BLOCKS)*len(KEYS)*SLOTS, "incomplete probes")
    records, seen, errors = {}, Counter(), Counter()
    for i, row in enumerate(probes):
        block, offset = divmod(i, len(KEYS)*SLOTS)
        phase, (trial, slot) = BLOCKS[block], divmod(offset, SLOTS)
        issue = f"{phase} trial {trial} slot {slot}"
        require((row["phase"], row["trial"], row["slot"]) == (phase, trial, slot), issue+" order")
        net = row["net"]
        start = BOUNDARY + i*WINDOW
        require(net["start"] == start and net["end"] == start+WINDOW-1, issue+" clock")
        require(net["edges"] == counts and net["routes"] == len(successor)
                and net["synapses"] == sum(counts)+len(KEYS)
                and all(net[k] == 0 for k in FROZEN), issue+" frozen graph")
        if slot == 0:
            previous = None
            cue = row["expected"]
            require(cue in set(KEYS) and (phase, cue) not in records, issue+" invalid cue")
            target = table.index(cue)
            output, planned = [], []
        else:
            previous = output[-1]
            seen[previous] += 1
            target = successor.get(planned[-1])
        require(row["expected"] == (None if target is None else table[target]), issue+" target")
        check_port(row["copy"], previous, issue+" actual feedback")
        base = reference(net, slot, previous, visual, feedback)
        measured = list(map(exact, net["drive"]))
        chosen = select(measured)
        check_port(net["choice"], chosen, issue+" readout")
        check_port(row["port"], chosen, issue+" physical port")
        require(row["sent"] == (None if chosen is None else table[chosen]), issue+" sent key")
        kind = "visual" if not slot else "copy" if previous is not None else "idle"
        error = max(abs(a-b) for a, b in zip(base, measured, strict=True))
        errors[kind] = max(error, errors[kind])
        if not slot:
            records[phase, cue] = base, planned, output
        planned.append(target)
        output.append(chosen)
    return records, seen, errors


def summarize(records, seen, errors, feedback, successor):
    epsilon = max(errors.values())
    robust = {p: margin(base, successor.get(p), epsilon) for p, base in feedback.items()}
    coverage = {}
    groups = dict(transition=set(successor), stop=set(PORTS)-set(successor), idle={None})
    for name, ports in groups.items():
        limit = min(radius(feedback[p], successor.get(p)) for p in ports)
        coverage[name] = dict(rows=len(ports), observed=sum(p in seen for p in ports),
                              windows=sum(seen[p] for p in ports),
                              min_radius=float(limit),
                              robust=sum(robust[p] for p in ports),
                              observed_robust=sum(p in seen and robust[p] for p in ports))
    scores = {}
    for phase in BLOCKS:
        totals = Counter()
        uncovered, failed = [], []
        for cue in KEYS:
            first, planned, output = records[phase, cue]
            # Pair hypotheses use the desired path. The error bound above
            # used only the observed path, even after an incorrect answer.
            start = margin(first, planned[0], epsilon)
            suffix = all(robust[p] for p in planned[:-1])
            certified, correct = start and suffix, output == planned
            long = planned[2] is not None
            require(not certified or correct, "certified replay disagrees with observation")
            totals.update(trials=1, first_robust=int(start), suffix_robust=int(suffix),
                          robust=int(certified), exact=int(correct), long=int(long),
                          long_robust=int(long and certified), long_exact=int(long and correct))
            if not certified:
                uncovered.append(cue)
            if not correct:
                failed.append(cue)
        limit = min(radius(base, plan[0]) for (block, _), (base, plan, _) in records.items()
                    if block == phase)
        scores[phase] = dict(totals, min_first_radius=float(limit),
                             uncovered="".join(uncovered), failed="".join(failed))
    return dict(max_error=float(epsilon), exact_error=str(epsilon),
                errors={k: float(v) for k, v in errors.items()},
                coverage=coverage, scores=scores)


def inspect(folder, binary=BINARY):
    meta = json.loads((folder / "meta.json").read_text())
    snapshot = folder / "learned.nvm"
    inspector = journal.fingerprint(binary)
    require(meta.get("completed") and meta.get("sequence") and meta["layout"] in ("normal", "reverse")
            and meta["threshold"] == THRESHOLD and meta["restart_at"] == PRACTICE_ROWS
            and meta["binary"] == inspector
            and journal.fingerprint(folder / "journal.jsonl") == meta["hashes"]["journal.jsonl"]
            and journal.fingerprint(snapshot) == meta["checkpoint"], "incomplete or changed run")
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    rows = list(journal.entries(folder))
    successor = practiced(rows[:PRACTICE_ROWS], table)
    graph = json.loads(subprocess.check_output([binary, "--inspect", snapshot]))
    visual, feedback, counts = projection(graph, successor)
    records, seen, errors = measure(rows[PRACTICE_ROWS:], table, successor, visual, feedback, counts)
    return dict(seed=meta["seed"], layout=meta["layout"], inspector=inspector,
                checkpoint=meta["checkpoint"], visual_edges=sum(map(len, visual)),
                practiced_copy_edges=len(successor), windows=len(records)*SLOTS,
                **summarize(records, seen, errors, feedback, successor))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    print(journal.compact(inspect(args.folder, args.binary.resolve())))
