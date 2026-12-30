"""Independently replay every proposed movement exchange and rescore native traces."""

from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from statistics import mean

import numpy as np

from .audit_draw import Draw
from .audit_forecast import audit as behavior
from .trials import read


@lru_cache(maxsize=2)
def initial(seed):
    rng = Draw(seed ^ 0x367B9AED)
    rng.shuffle(list(range(128)))  # the original generator first permutes 128 sides
    rows = []
    for _ in range(128):
        order = list(range(16))
        rng.shuffle(order)
        rows.append(order[:6])
    return rows


@lru_cache(maxsize=4)
def proposals(seed, rounds):
    rng = Draw(seed ^ 0x855C314F)
    targets = list(range(128))
    codes = list(range(36))
    groups = []
    for _ in range(rounds):
        rng.shuffle(targets)
        pairs = []
        for a, b in zip(targets[::2], targets[1::2], strict=True):
            rng.shuffle(codes)
            pairs.append((a, b, bytes(codes)))
        groups.append(pairs)
    return groups


def histories(seed, observed, shuffle):
    if not shuffle:
        return observed
    rng = Draw(seed ^ 0x368A1451)
    ids = list(range(len(observed)))
    output = [[0] * 16 for r in observed]
    for j in range(16):
        rng.shuffle(ids)
        for t, idx in enumerate(ids):
            output[t][j] = observed[idx][j]
    return output


def move(seed, rule, rounds, observations):
    # Score the change by removing all pairs involving the outgoing source,
    # then adding all pairs involving the incoming source. Leave other pairs untouched.
    rows = [r.copy() for r in initial(seed)]
    if rule == "fixed":
        return rows, [0] * rounds
    W = [[0] * 16 for _ in range(16)]
    for trace in observations:
        for i, j in combinations(range(16), 2):
            if trace[i] and trace[j] and abs(trace[i] - trace[j]) <= 200:
                W[i][j] += 1
                W[j][i] += 1
    change = []
    for group in proposals(seed, rounds):
        num = 0
        for a, b, codes in group:
            u, v = rows[a], rows[b]
            gains = {}
            for i, x in enumerate(u):
                if x in v:
                    continue
                costs = sum(W[x][s] for s in u) - sum(W[x][s] for s in v)
                for j, y in enumerate(v):
                    if y in u:
                        continue
                    effects = sum(W[y][s] for s in u) - sum(W[y][s] for s in v)
                    gain = effects - costs - 2 * W[x][y]
                    gains[i * 6 + j] = (
                        1 if rule == "random" else -gain if rule == "scatter" else gain
                    )
            best = max(gains.values(), default=0)
            if best > 0:
                code = next(k for k in codes if gains.get(k) == best)
                i, j = divmod(code, 6)
                u[i], v[j] = v[j], u[i]
                num += 1
        change.append(num)
    return rows, change


def anatomy(block):
    pure, major = 0, 0
    for row in block:
        bins = Counter(s // 8 for s in row)
        pure += len(bins) == 1
        major += max(bins.values())
    return pure / 128, major / 128


def informative(trace):
    """Coefficient multiplying the gain for a single active movement group."""
    weight = 0
    for row in trace:
        if len(row) != 16 or len(set(row[:8])) != 1 or len(set(row[8:])) != 1:
            raise ValueError("the two synchronous source pools are not preserved")
        x, y = row[0], row[8]
        weight += (x > 0) + (y > 0) - 2 * int(x > 0 and y > 0 and abs(x - y) <= 200)
    return weight


def audit(rows, estimates, confirmation):
    summary = behavior(rows, estimates, False)
    counts = Counter()
    pairs = {}
    cache = {}
    previous = None
    for trial in rows:
        meta = trial["description"]
        seed, name = meta["seed"], meta["name"]
        if previous != seed:
            cache.clear()
            previous = seed
        config = meta["spec"]["forecast"].get("formation")
        frames = [x["response"]["forecast"] for x in trial["records"]]
        levels = estimates["anatomy"][str(seed)]
        if not config:
            if name in levels or any("formation" in f for f in frames):
                raise ValueError("unexpected formation")
            if name == "off":
                pairs[seed, name] = frames
            continue
        a, b = [f["formation"] for f in frames]
        if a != b or a["before"] != initial(seed):
            raise ValueError("initial contacts or effect-dependent growth")
        rule, rounds = config["rule"], config["rounds"]
        used = histories(seed, a["observed"], rule == "shuffle")
        if used != a["used"]:
            raise ValueError("unexpected history permutation")
        sig = rule, rounds, tuple(map(tuple, used))
        if sig not in cache:
            cache[sig] = move(seed, rule, rounds, used)
        new, edits = cache[sig]
        if edits != a["accepted"] or new != a["after"]:
            raise ValueError(("different swaps", seed, name))
        if rule == "align":
            # With exactly two perfectly synchronous pools, verify the reduction
            # to a single informative input for every archived history.
            if informative(used):
                shape = ("canonical", rounds)
                if shape not in cache:
                    cache[shape] = move(seed, "align", rounds, [[1] * 8 + [0] * 8])
                if cache[shape] != (new, edits):
                    raise ValueError("pool reduction failed")
                counts["one_sufficient"] += 1
            elif any(edits):
                raise ValueError("zero gain produced a swap")
            else:
                counts["no_contrast"] += 1
        i, x = anatomy(a["before"])
        f, y = anatomy(new)
        if levels[name] != {
            "initial": i,
            "bundled": f,
            "before": x,
            "after": y,
            "exchanges": sum(edits),
            "observed": sum(any(trace) for trace in a["observed"]),
        }:
            raise ValueError("incorrect structural report")
        if len(used) == 6 and any(config["inputs"]):
            frames0 = frames[0]["batches"][0]["tests"]
            for j, tr in enumerate(a["observed"]):
                # The six i/m pictures induce the same copies before and after the
                # lamp history. Neither context nor the lamp is wired into the first motor bank.
                observed = {
                    n - 772: t
                    for n, t in frames0[2 * j]["before"] + frames0[2 * j]["after"]
                    if 772 <= n < 788
                }
                if tr != [observed.get(k, 0) for k in range(16)]:
                    raise ValueError("copy traces differ from the physical motor bank")
                counts["motor_traces"] += 1
        counts["recordings"] += 1
        counts["swaps"] += sum(edits)
        counts["pairs"] += 64 * rounds
        if name.startswith(("sham", "quiet")):
            pairs[seed, name] = [
                {k: v for k, v in obj.items() if k != "formation"} for obj in frames
            ]
        if confirmation and name.startswith(("align-", "one_image-", "noise-")):
            pairs[seed, name] = frames
    if confirmation:
        for n in range(30260, 30292):
            for j in range(2):
                if pairs[n, f"quiet-{j}"] != pairs[n, f"sham-{j}"]:
                    raise ValueError("silent history changed responses")
                base = pairs[n, f"align-{j}"]
                for tag in ("one_image", "noise"):
                    samples = pairs[n, f"{tag}-{j}"]
                    informative_sample = informative(samples[0]["formation"]["observed"]) > 0
                    for x, y in zip(base, samples, strict=True):
                        same = (
                            x["batches"] == y["batches"]
                            and x["formation"]["after"] == y["formation"]["after"]
                        )
                        if same != informative_sample:
                            raise ValueError("inconsistent response to single group or noise")
                    counts[tag + "_same"] += informative_sample
        draws = np.random.default_rng(20261230).integers(32, size=(99999, 32))
        for ref in ("shuffle", "gain"):

            def rate(n, k):
                return mean(
                    estimates["starts"][str(n)][f"{k}-{j}"]["400-new"]["both"] for j in range(2)
                )

            delta = np.array([rate(n, "align") - rate(n, ref) for n in range(30260, 30292)])
            lo, hi = np.quantile(delta[draws].mean(axis=1), [0.0125, 0.9875])
            r = estimates["primary"][ref]
            if abs(r["mean"] - delta.mean()) > 1e-10 or not np.allclose(
                r["interval"], [lo, hi], rtol=0, atol=1e-10
            ):
                raise ValueError("wrong paired interval")
    elif any(pairs[n, "sham"] != pairs[n, "off"] for n in range(30240, 30246)):
        raise ValueError("sham altered behavior")
    return summary | dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--confirmation", action="store_true")
    args = p.parse_args()
    print(audit(read(args.archive), read(args.estimates), args.confirmation))
