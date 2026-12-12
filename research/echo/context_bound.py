"""E6. Compare CheckContextScale predictions with the recorded third-key volleys.

Smaller widths here mean prefixes of the live population, all receiving
the live actions. Separate replays can choose different actions.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import subprocess

from observatory import journal
from .audit import require
from .margin import exact
from .run import BINARY, KEYS
from .sequence_audit import COPY, FROZEN, WINDOW, check_port, select

WIDTHS = (0, 256, 1024, 4096, 16384)
WIRING = 91
PORTS = range(len(KEYS))
MOTOR = COPY + len(KEYS)
EXTRA = MOTOR + len(KEYS)
TRAIN = 320
BOUNDARY = (208 + 128)*WINDOW + 1
SPANS = (WINDOW, 600, 600, 600, 600, WINDOW-2400)


def ordered_inputs(width, seed=WIRING):
    """Generate an independent width from the SplitMix64 specification in width.rs."""
    mask = (1 << 64) - 1
    cutoff = (1 << 64) % len(KEYS)
    for _ in range(width):
        inputs = []
        while len(inputs) < 3:
            seed = (seed + 0x9E3779B97F4A7C15) & mask
            z = ((seed ^ (seed >> 30)) * 0xBF58476D1CE4E5B9) & mask
            z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & mask
            z ^= z >> 31
            if z >= cutoff and z % len(KEYS) not in inputs:
                inputs.append(z % len(KEYS))
        yield tuple(inputs)


def sampled(width, seed=WIRING):
    return map(set, ordered_inputs(width, seed))


def projection(graph, boundary=BOUNDARY):
    """Read the fixed incoming triples, keeping absolute IDs for spike comparison."""
    require(graph["next"] == boundary, "unexpected model boundary")
    incoming = [set() for _ in range(WIDTHS[-1])]
    anchors = set()
    outgoing = {}
    for source, output, value, plastic, delay in graph["edges"]:
        target = MOTOR + output
        require(type(plastic) is bool and delay == 10 and 0 <= source < EXTRA + len(incoming)
                and MOTOR <= target < EXTRA + len(incoming), "invalid projection")
        if target >= EXTRA:
            inputs = incoming[target-EXTRA]
            require(not plastic and COPY <= source < MOTOR and exact(value) == exact(0.92)
                    and source-COPY not in inputs, "invalid context input")
            inputs.add(source-COPY)
        elif not plastic:
            require(source == COPY+output and output not in anchors and exact(value) == exact(0.1),
                    "invalid motor anchor")
            anchors.add(output)
        else:
            require(source < MOTOR or source >= EXTRA, "unexpected motor feedback")
            if source >= EXTRA:
                require((source, output) not in outgoing, "duplicate context output")
                weight = exact(value)
                require(0 < weight <= 1, "invalid context weight")
                outgoing[source, output] = weight
    require(anchors == set(PORTS), "missing motor anchor")
    for width in WIDTHS:
        require(incoming[:width] == list(sampled(width)), f"wiring mismatch at width {width}")
    targets = {p: set() for p in PORTS}
    for cell, inputs in enumerate(incoming, EXTRA):
        for p in inputs:
            targets[p].add(cell)
    return targets, outgoing


def groups(seed):
    letters = "".join(random.Random(seed).sample(KEYS, len(KEYS)))
    return [letters[i:i+6] for i in range(0, 24, 6)]


def volley(targets, first, second):
    # A repeated action at +600 us falls inside the copy cell's 1000 us refractory period.
    if first is None or second is None or first == second:
        return set()
    return targets[first] & targets[second]


def training(rows, table, forks):
    """Verify which physical triples had a third copy within the learning window."""
    plan = {s for a, b, x, c, d, e in forks for s in (a+x+c, b+x+d, c+e, d+e)}
    fragments = [[] for _ in range(128)]
    require(len(rows) == TRAIN, "missing training rows")
    previous = -1
    for row in rows:
        trial, slot = row["trial"], row["slot"]
        require(row["phase"] == "practice" and trial in range(128)
                and trial == previous + int(slot == 0) and slot == len(fragments[trial])
                and slot < 3, "incorrect training slot")
        previous = trial
        p, net = row["copy"], row["net"]
        require(type(p) is int and p in PORTS and table[p] == row["sent"], "wrong training copy")
        check_port(row["port"], p, "wrong training port")
        start = 1 + (208+trial)*WINDOW + 600*slot
        copies = [(t, c) for t, c in net["spikes"] if COPY <= c < MOTOR]
        require(net["start"] == start and copies == [(start, COPY+p)], "training copy timing")
        fragments[trial].append(p)
    words = ["".join(table[p] for p in fragment) for fragment in fragments]
    require(all(set(words[i:i+16]) == plan for i in range(0, 128, 16)), "training fragments")
    return {tuple(f) for f in fragments if len(f) == 3}


def growth(targets, triples, outgoing):
    """A shared cell can project to both answers. Compare pairs, not just totals."""
    expected = {(cell, goal) for first, second, goal in triples
                for cell in volley(targets, first, second)}
    missing, extra = expected - outgoing.keys(), outgoing.keys() - expected
    require(not missing and not extra,
            f"context outputs differ: {len(missing)} missing, {len(extra)} unexpected")
    return dict(triples=len(triples), expected=len(expected), matched=len(outgoing),
                missing=len(missing), unexpected=len(extra),
                min_weight=float(min(outgoing.values())) if outgoing else None,
                max_weight=float(max(outgoing.values())) if outgoing else None)


def subset(cells, width):
    return {i for i in cells if i < EXTRA+width}


def selectivity(targets, table, forks, width):
    branches = {}
    for a, b, x, *_ in forks:
        ax = subset(volley(targets, table.index(a), table.index(x)), width)
        bx = subset(volley(targets, table.index(b), table.index(x)), width)
        branches[x] = dict(a=a, b=b, ax=len(ax), bx=len(bx), common=len(ax & bx),
                           only_ax=len(ax-bx), only_bx=len(bx-ax))
    return dict(branches=branches,
                distinct=sum(bool(r["only_ax"] or r["only_bx"]) for r in branches.values()),
                both_sides=sum(bool(r["only_ax"] and r["only_bx"]) for r in branches.values()))


def actual_pair(rows, table, expected, start, context_edges):
    """Recover physical feedback independently of which prefix was requested."""
    previous = first = None
    for slot, row in enumerate(rows):
        net = row["net"]
        require(row["slot"] == slot and row["expected"] == (expected[slot] if slot < 4 else None),
                "incorrect target or slot")
        require(net["start"] == start and net["end"] == start + SPANS[slot] - 1, "wrong timing")
        require(net["hidden"] == WIDTHS[-1] and net["neurons"] == EXTRA + WIDTHS[-1]
                and net["context_edges"] == context_edges and all(net[k] == 0 for k in FROZEN),
                "wrong or changing test population")
        check_port(row["copy"], previous, "feedback inconsistent with action")
        if slot <= 2:
            copies = [(t, c) for t, c in net["spikes"] if COPY <= c < MOTOR]
            silent = previous is None or (slot == 2 and previous == first)
            require(copies == ([] if silent else [(start, COPY + previous)]), "copy spike mismatch")
            spikes = [(t, c) for t, c in net["spikes"] if c >= EXTRA]
            require(all(slot == 2 and t == start + 10 and c < EXTRA + WIDTHS[-1] for t, c in spikes)
                    and len(set(spikes)) == len(spikes), "unexpected context spike")
            if slot == 1:
                first = previous
            if slot == 2:
                second = previous
                observed = {c for _, c in spikes}
        previous = select(list(map(exact, net["drive"])))
        check_port(net["choice"], previous, "decision mismatch")
        check_port(row["port"], previous, "physical action mismatch")
        require(row["sent"] == (None if previous is None else table[previous]), "key mismatch")
        start += SPANS[slot]
    return first, second, observed


def compare(probes, table, forks, targets, context_edges):
    patterns = {p: p+x+q+e for a, b, x, c, d, e in forks for p, q in ((a, c), (b, d))}
    require(len(probes) == 2*len(patterns)*len(SPANS), "incomplete tests")
    totals, cases = Counter(), []
    start = BOUNDARY
    for phase in ("shift", "zoom"):
        remaining = set(patterns)
        for trial in range(8):
            offset = len(cases)*len(SPANS)
            rows = probes[offset:offset+len(SPANS)]
            cue = rows[0]["expected"]
            require(cue in remaining and all(r["phase"] == phase and r["trial"] == trial for r in rows),
                    "duplicate or misplaced trial")
            remaining.remove(cue)
            first, second, observed = actual_pair(rows, table, patterns[cue], start, context_edges)
            predicted = volley(targets, first, second)
            actual = "".join("-" if p is None else table[p] for p in (first, second))
            for width in WIDTHS:
                seen = subset(observed, width)
                require(seen == subset(predicted, width),
                        f"wrong spike IDs at {phase} trial {trial}, inputs {actual}, width {width}")
                totals[width] += len(seen)
            cases.append(dict(phase=phase, trial=trial, expected=patterns[cue][:2],
                              actual=actual, spikes=len(observed)))
            start += sum(SPANS)
    return cases, totals


def inspect(folder, binary=BINARY):
    meta = json.loads((folder / "meta.json").read_text())
    snapshot = folder / "learned.nvm"
    inspector = journal.fingerprint(binary)
    require(meta.get("completed") and meta.get("context") and meta["hidden"] == WIDTHS[-1]
            and meta["layout"] in ("normal", "reverse") and meta["binary"] == inspector
            and meta["wiring"] == WIRING and meta["motor_tau"] in (50, 300) and meta["threshold"] == 0.25
            and meta["restart_at"] == TRAIN
            and journal.fingerprint(folder / "journal.jsonl") == meta["hashes"]["journal.jsonl"]
            and journal.fingerprint(snapshot) == meta["checkpoint"], "incomplete or changed run")
    graph = json.loads(subprocess.check_output([binary, "--inspect", snapshot]))
    targets, outgoing = projection(graph)
    initial = folder / "initial.nvm"
    require(journal.fingerprint(initial) == meta["initial"], "changed calibration")
    old_graph = json.loads(subprocess.check_output([binary, "--inspect", initial]))
    calibrated, prior_edges = projection(old_graph, 208*WINDOW + 1)
    require(calibrated == targets and not prior_edges, "unexpected initial wiring")
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    forks = groups(meta["seed"])
    rows = list(journal.entries(folder))
    connections = growth(targets, training(rows[:TRAIN], table, forks), outgoing)
    cases, totals = compare(rows[TRAIN:], table, forks, targets, len(outgoing))
    return dict(seed=meta["seed"], layout=meta["layout"], inspector=inspector,
                checkpoint=meta["checkpoint"], wiring_seed=WIRING, nested=True,
                motor_tau=meta["motor_tau"], context_edges=len(outgoing), growth=connections,
                matched_inputs=sum(c["actual"] == c["expected"] for c in cases),
                live_prefixes={w: dict(**selectivity(targets, table, forks, w),
                                      matching_volleys=len(cases), observed_spikes=totals[w]) for w in WIDTHS},
                cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    print(journal.compact(inspect(args.folder, args.binary.resolve())))
