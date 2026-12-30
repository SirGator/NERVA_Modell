"""Identify the probes from recorded electrode patterns and audit motor selectivity."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations, permutations, product
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import (
    action,
    assert_equal,
    input_bits,
    observed,
    pictures,
)
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .budget_replay import verify

SYMBOLS = "imcxhry"
VIEWS = ("zoom2", "joint", "bold")


def sequence(pattern, paired):
    cues = input_bits(pattern)
    if not paired:
        return cues
    return tuple(
        c | (((pattern.get(t, 0) >> 675) % (1 << 128)) << 128)
        for c, t in zip(cues, (1, 2401, 3601), strict=True)
    )


def selected_bits(events, paired):
    spikes = events.get(7901, 0)
    bits = (spikes >> 480) % 2**128
    if paired:
        bits |= ((spikes >> 1059) % 2**128) << 128
    return bits


def classroom(output, program, ports, world, bank=None):
    if bank is None:
        bank = pictures()
    if len(output["training"]) != 48 * len(program):
        raise ValueError("different duration")
    for j, rule in enumerate(program):
        expected = Counter()
        for v, (k, port), query, slot in product(
            ("base", "zoom", "font"), ports.items(), "wg", (0, 1)
        ):
            selected = (int(query == "g") + world + int(rule == "N")) % 2
            if rule == "M":
                order = list(ports.values())
                port = order[order.index(port) ^ 1]
            teach = 255 << (8 * port) if selected == slot else 0
            first, second = (0, bank[v, k]) if slot else (bank[v, k], 0)
            expected[(bank[v, query], first, second), teach] += 1
        actual = Counter()
        for item in output["training"][j * 48 : j * 48 + 48]:
            pattern = observed(item)
            actual[
                sequence(pattern, "dual" in output["timed_visual"]),
                pattern.get(6201, 0) >> 128 & 0xFFFFFFFF,
            ] += 1
        if actual != expected:
            raise ValueError("different exposure or motor supervision")


def assess(row, counts, rotation=None, *, signals=None, ordered=False):
    info = row["description"]
    spec = info["spec"]
    seed = info["seed"]
    values = list(range(4))
    random.Random(f"ports/{seed}").shuffle(values)
    keys = (
        SYMBOLS[:4] if rotation is None else list(combinations(SYMBOLS, 4))[(seed - rotation) % 35]
    )
    ports = dict(zip(keys, values, strict=True))
    if signals is None:
        signals = pictures()
    queries = {signals[v, q]: (v, int(q == "g")) for v in VIEWS for q in "wg"}
    lookup = {v: {signals[v, t]: t for t in SYMBOLS + "-"} for v in VIEWS}
    outcomes = defaultdict(list)
    combined = defaultdict(list)
    hits = Counter()
    for w, r in zip((0, 1), row["records"], strict=True):
        z = r["response"]
        if not same_config(spec["config"], z["timed_visual"]) or spec["retrieval"] != z.get(
            "retrieval", {}
        ).get("caps"):
            raise ValueError("unplanned circuit")
        classroom(z, spec["program"], ports, w, bank=signals)
        counts.update(verify(z))
        counts["runs"] += 1
        seen = set()
        if z["tests"][-1] != {"events": [], "changes": [0, 0, 0]}:
            raise ValueError("blank input must be silent")
        last = spec["program"][-1]
        if ordered:
            order = iter(product(VIEWS, permutations(SYMBOLS + "-", 2), (0, 1)))
        for trial in z["tests"][:-1]:
            obs = observed(trial)
            paired = "dual" in spec["config"]
            cue, left, right = sequence(obs, paired)
            if ordered:
                # Different templates can share a physical readout. Verify the
                # entire recorded sequence without decoding a name from it.
                v, pair, q = next(order)
                expected = tuple(signals[v, key] for key in ("wg"[q], *pair))
                if (cue, left, right) != expected:
                    raise ValueError("different electrode sequence")
                seen.add((v, pair, q))
            else:
                v, q = queries[cue]
                pair = lookup[v][left], lookup[v][right]
                if left == right or (cue, left, right) in seen:
                    raise ValueError("repeated sign or repeated question")
                seen.add((cue, left, right))
            index = int(bool(q) != bool(w)) ^ int(last == "N")
            key, other = pair[index], pair[1 - index]
            motor = action(obs)
            state = "empty" if key == "-" else ("familiar" if key in keys else "novel")
            target = ports.get(key)
            if target is not None and last == "M":
                target = values[values.index(target) ^ 1]
            correct = motor == target
            inner = selected_bits(obs, paired)
            outcomes[state].append(correct)
            outcomes[state + "_exact"].append(inner == signals[v, key])
            if key != "-":
                hits[f"{v}-{key}"] += int(correct)
                outcomes[state + "_tie"].append(motor == -1)
                outcomes[state + "_active"].append(motor not in (-1, None))
                if other != "-" and len(set(pair).intersection(keys)) == 1:
                    outcomes[state + "_mixed"].append(correct)
            if set(pair).issubset(set(keys) | {"-"}):
                for i, j in combinations(keys, 2):
                    if set(pair).issubset({i, j, "-"}):
                        combined[v, i, j].append(correct)
        if len(seen) != 336:
            raise ValueError("missing visual question")
    if len(combined) != 18 or any(len(x) != 24 for x in combined.values()):
        raise ValueError("incomplete set of known pairs")
    outcomes["full"] = [all(x) for x in combined.values()]
    rates = {k: mean(a) for k, a in outcomes.items()}
    rates["balanced"] = mean([rates["novel"], rates["familiar"]])
    return rates, dict(hits)


def audit(rows, x, seeds, names, rotation=None):
    counts = Counter()
    todo = set(product(seeds, names))
    if (
        set(x["means"]) != set(names)
        or set(x["starts"]) != set(map(str, seeds))
        or set(x["by_sign"]) != set(x["starts"])
    ):
        raise ValueError("unmatched groups")
    for row in rows:
        meta = row["description"]
        n, k = meta["seed"], meta["name"]
        todo.remove((n, k))
        rates, hits = assess(row, counts, rotation)
        assert_equal(rates, x["starts"][str(n)][k])
        if hits != x["by_sign"][str(n)][k]:
            raise ValueError("different per-sign totals")
    if todo or not counts["runs"]:
        raise ValueError("incomplete cohort")
    for k, out in x["means"].items():
        assert_equal(out, {m: mean(s[k][m] for s in x["starts"].values()) for m in out})
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    arms = "original threshold strict lower output during original_limit loose tight long return continuous"
    print(audit(read(a.archive), read(a.estimates), range(30810, 30814), arms.split()))
