"""H129. Match observed demonstrations to earlier *own* visual consequences.

python -B -m intrinsic.binding_exposure H128 PRIVATE/exposure.json [--history]

Offline diagnostic. Uses only completed training recordings. The nearest-neighbour
rule is external. No inferred labels, coordinates or scores reach the network.
The history switch stops after H120 shift and H124 fast. Journal indices, slots,
episodes and cursor columns are zero-based. The first and second halves are 1/2.
"""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
import math
import os
from pathlib import Path

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .letter_optics import sensor
from .pool_actions import cursor
from .pool_check import CHANNELS, PIXELS, SIDE, rates
from .terminal_audit import ATTENUATE, PORTS, TICKS, pixels, read

TARGETS = tuple("lspwd")
ARMS = ("aligned", "crossed", "fixed", "fixed_cross")
VIEWS = ("rates", "spikes")
SCOPES = ("any", "column")


@dataclass
class Sample:
    info: dict
    rates: np.ndarray
    spikes: np.ndarray


def received(net, sent):
    """Total registered receptor impulses per channel over the next 320 ms."""
    counts = np.zeros(CHANNELS, np.int32)
    require(len(net["visual_trace"]) == len(net["bins"]) == TICKS, "tick count")
    for j, (events, b) in enumerate(zip(net["visual_trace"], net["bins"], strict=True)):
        require(b["copy"] == [j == 0 and sent == [k] for k in PORTS], "wrong motor copy")
        prev, planes = -1, [0, 0, 0]
        for ch, n in events:
            require(prev < ch < CHANNELS and 1 <= n <= 10, "channel order or count")
            planes[ch//PIXELS] += n
            counts[ch] += n
            prev = ch
        require(planes == b["planes"] and sum(planes) == b["visual"], "receptor totals")
    return counts[PIXELS:]


def key_events(folder):
    with (folder/"actions.jsonl").open() as stream:
        events = [r for r in map(json.loads, stream) if r["type"] == "keys"]
    times = [r["t"] for r in events]
    require(times == sorted(times), "keyboard timing")

    def check(row):
        events_here = events[bisect_left(times, row["decided"]):bisect_right(times, row["released"])]
        keys = row["sent"] or row["external"]
        if not keys:
            require(not events_here, "unreported input")
            return
        require(len(keys) == 1 and keys[0] in PORTS and not (row["sent"] and row["external"]),
                "ambiguous input")
        source = "neuronal" if row["sent"] else "demo"
        require([(r["origin"], r["values"]) for r in events_here] == [(source, keys), (source, [])]
                and events_here[0]["t"] < events_here[1]["t"], "physical key mismatch")
    return check


def recording(root, name, arms, episodes, offset=0, parent=None):
    folder = root/"train"
    meta = read(folder/"meta.json")
    study = read(root/"study.json")
    require(meta.get("completed") and (meta["protocol"], meta["role"], study["study"]) == (name, "train", name)
            and meta["study"] == journal.fingerprint(root/"study.json")
            and all(meta["hashes"][k] == journal.fingerprint(folder/k) for k in ("journal.jsonl", "actions.jsonl")),
            "incomplete training or altered record")
    if parent:
        require((study["parent"]["sha256"], study["parent"]["last_action"], study["parent"]["tick"]) ==
                (parent["after"], parent["pending"], parent["tick"]+32*parent["count"]) and
                study["artifacts"]["start.nvm"] == parent["after"], "unrelated parent branch")
    runs = [r for r in meta["runs"] if r["arm"] in arms]
    require(len(runs) == 2*len(arms), "branch count")
    for j, run in enumerate(runs):
        require((run["arm"], run["part"], run["first"], run["count"]) ==
                (arms[j//2], j%2, offset+j*8*episodes, 8*episodes), "training branch order")
        previous = runs[j-1] if j%2 else parent
        if previous:
            require((run["before"], run["previous"], run["tick"]) ==
                    (previous["after"], previous["pending"], previous["tick"]+32*previous["count"]),
                    "discontinuous training")
    check_keys = key_events(folder)

    @lru_cache(maxsize=64)
    def frame(image, key):
        rgb = sensor(folder, dict(image=image, sensor=key))
        pos = cursor(rgb)
        return sensory_audit.features(rgb, SIDE)["gray"], None if pos is None else (pos[0]-381)//10

    def sample(row, nxt, info):
        if nxt is None:
            info["excluded"] = "episode_end"
            return
        require((nxt["trial"], nxt["slot"], nxt["executed"], nxt["net"]["start"]) ==
                (row["trial"], row["slot"]+1, row["sent"], row["net"]["end"]+1), "feedback or timing")
        # after is the raw image. sensor() verifies next.sensor == next.image // 5.
        info["raw_equal"] = row["after"] == nxt["image"]
        if not info["raw_equal"] and pixels(folder, row["after"]).translate(ATTENUATE) != pixels(folder, nxt["sensor"]):
            info["excluded"] = "sensor_drift"
            return
        old, col = frame(row["image"], row["sensor"])
        new, _ = frame(nxt["image"], nxt["sensor"])
        hz = rates(new, old, "mixed")[0][1:].ravel()
        spikes = received(nxt["net"], row["sent"])
        info.update(column=col, before=row["sensor"], after=nxt["sensor"],
                    hz=float(hz.sum(dtype=np.float64)), pulses=int(spikes.sum()),
                    rate_hash=sha256(hz.astype("<f4").tobytes()).hexdigest(),
                    spike_hash=sha256(spikes.astype("<i4").tobytes()).hexdigest())
        return Sample(info, hz, spikes)

    samples, events = [], []
    entries = iter(journal.entries(folder))
    for _ in range(offset):
        next(entries)
    for ai, arm in enumerate(arms):
        for episode in range(episodes):
            rows = [next(entries) for _ in range(16)]
            for slot, r in enumerate(rows):
                index = offset+(ai*episodes+episode)*16+slot
                role = "observe" if slot < 6 else "own"
                require((r["i"], r["arm"], r["episode"], r["slot"], r["role"], r["sent"]) ==
                        (index, arm, episode, slot, role, [] if slot < 6 else r["net"]["keys"])
                        and not (r["external"] and role == "own"), "unexpected training schedule")
                check_keys(r)
                if not r["sent"] and not (name == "H128" and r["external"] and r["external"] != ["ret"]):
                    continue
                key, = r["sent"] or r["external"]
                require(bool(r["sent"]) or key in TARGETS, "unexpected demonstration")
                info = dict(id=f"{name}.{index}", arm=arm, episode=episode, slot=slot, key=key,
                            own=bool(r["sent"]))
                events.append(info)
                item = sample(r, rows[slot+1] if slot < 15 else None, info)
                if item is not None:
                    samples.append(item)
    manifest = dict(manifest=journal.fingerprint(folder/"meta.json"), journal=meta["hashes"]["journal.jsonl"],
                    actions=meta["hashes"]["actions.jsonl"])
    return samples, events, runs[-1], manifest


def inventory(events):
    eligible = [r for r in events if "excluded" not in r]
    return dict(presses=len(events), eligible=len(eligible),
                excluded=dict(Counter(r["excluded"] for r in events if "excluded" in r)),
                recovered_raw_drift=sum(not r["raw_equal"] for r in eligible),
                unknown_column=sum(r["column"] is None for r in eligible),
                keys=dict(Counter(r["key"] for r in eligible)),
                unique_rates=len({r["rate_hash"] for r in eligible}),
                unique_spikes=len({r["spike_hash"] for r in eligible}))


def nearest(pool, distances, eligible):
    """Resolve all exact L1 minima together. Target labels are not available here."""
    if not len(eligible):
        return dict(prediction=None, distance=None, labels=[], neighbors=[])
    cost = distances[eligible].min()
    indices = eligible[distances[eligible] == cost]
    labels = sorted({pool[i].info["key"] for i in indices})
    return dict(prediction=labels[0] if len(labels) == 1 else None, distance=float(cost), labels=labels,
                neighbors=[pool[i].info["id"] for i in indices])


def classify(pool, query):
    info = query.info
    require(not info["own"] and all(s.info["own"] for s in pool), "invalid reference or query")
    require(all(s.info["arm"] in ("shift", "fast") or
                (s.info["arm"] == info["arm"] and s.info["episode"] < info["episode"])
                for s in pool), "other arm or future action")
    col = info["column"]
    same = np.asarray([col is not None and s.info["column"] == col for s in pool], dtype=bool)
    sets = dict(any=np.arange(len(pool)), column=np.flatnonzero(same))
    out = dict(id=info["id"], target=info["key"], arm=info["arm"], half=1+info["episode"]//8, column=col)
    for view in VIEWS:
        # All 8192 values participate. Convert binary32 to binary64 before subtraction.
        values = np.asarray([getattr(s, view) for s in pool], dtype=np.float64).reshape(len(pool), 2*PIXELS)
        distances = np.abs(values-getattr(query, view)).sum(axis=1)
        for scope, indices in sets.items():
            vote = nearest(pool, distances, indices)
            vote.update(pool=len(indices), target_count=sum(pool[i].info["key"] == info["key"] for i in indices))
            out[view+"_"+scope] = vote
    return out


def permutation(counts):
    """Exact score histogram for one uniform relabeling of all ports.

    A target picks a distinct source port. Each injection is equally frequent
    under a full permutation. Descending masks cannot use a port twice.
    """
    rows, cols = counts.shape
    n = int(counts.sum())
    ways = np.zeros((1 << cols, n+1), np.int64)
    ways[0, 0] = 1
    for row in counts:
        for mask in reversed(range(1 << cols)):
            for j, weight in enumerate(row):
                if not mask & (1 << j):
                    ways[mask | (1 << j), weight:] += ways[mask, :n+1-weight]
    require(int(ways[-1].sum()) == math.perm(rows, cols), "permutation count")
    return ways[-1]


def score(queries, method, test=True):
    pairs = np.zeros((len(PORTS), len(TARGETS)), np.int64)
    votes = [q[method] for q in queries]
    for q, vote in zip(queries, votes, strict=True):
        if vote["prediction"] is not None:
            pairs[PORTS.index(vote["prediction"]), TARGETS.index(q["target"])] += 1
    hits = int(sum(pairs[PORTS.index(t), i] for i, t in enumerate(TARGETS)))
    answered = int(pairs.sum())
    abstain = len(votes)-answered
    ties = sum(len(v["labels"]) > 1 for v in votes)
    absent_pool = sum(not v["pool"] for v in votes)
    require(abstain == ties+absent_pool, "unexplained abstention")
    report = dict(queries=len(queries), target_seen=sum(v["target_count"] > 0 for v in votes), hits=hits,
                  wrong=answered-hits, abstain=abstain, tied_labels=ties, empty_pool=absent_pool,
                  target_in_minimum=sum(q["target"] in q[method]["labels"] for q in queries),
                  exact=sum(v["distance"] == 0 for v in votes),
                  predictions=dict(Counter(v["prediction"] for v in votes if v["prediction"] is not None)))
    if test:
        hist = permutation(pairs)
        report["relabel"] = dict(expected=answered/len(PORTS), assignments=int(hist.sum()),
                                 at_least_observed=int(hist[hits:].sum()),
                                 fraction=float(hist[hits:].sum()/hist.sum()), histogram=hist.tolist())
        report["by_key"] = {k: score([q for q in queries if q["target"] == k], method, False) for k in TARGETS}
    return report


def summary(queries):
    return {period: {v+"_"+s: score([q for q in queries if half is None or q["half"] == half], v+"_"+s)
                     for v in VIEWS for s in SCOPES}
            for period, half in (("all", None), ("first", 1), ("second", 2))}


def evaluate(history, samples, events):
    queries, arms = [], {}
    for arm in ARMS:
        selected = [s for s in samples if s.info["arm"] == arm]
        own = [e for e in events if e["arm"] == arm and e["own"]]
        demos = [e for e in events if e["arm"] == arm and not e["own"]]
        require(Counter(e["key"] for e in demos) == Counter({k: 8 for k in TARGETS}), "demonstrations")
        # Use a fresh copy of the same pre-H128 experience for each branch.
        pool = list(history)
        for ep in range(16):
            batch = [s for s in selected if s.info["episode"] == ep]
            queries.extend(classify(pool, s) for s in batch if not s.info["own"])
            pool.extend(s for s in batch if s.info["own"])
        scored = [q for q in queries if q["arm"] == arm]
        arms[arm] = dict(own=inventory(own), demonstrations=inventory(demos), scores=summary(scored))
    return dict(arms=arms, queries=queries, scores=summary(queries))


def audit(root, history):
    prior, actions, parent, a = recording(root.parent/"H120", "H120", ("shift",), 8, offset=128)
    recent, keys, parent, b = recording(root.parent/"H124", "H124", ("fast",), 8, offset=256, parent=parent)
    out = dict(protocol="H129", history_only=history, ports=PORTS, source=journal.fingerprint(Path(__file__)),
               references=dict(H120=a, H124=b), history=dict(H120=inventory(actions), H124=inventory(keys)),
               events=actions+keys)
    if not history:
        samples, events, _, ref = recording(root, "H128", ARMS, 16, parent=parent)
        out["references"]["H128"] = ref
        out["events"].extend(events)
        out.update(evaluate(prior+recent, samples, events))
    return out


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--history", action="store_true")
    args = cli.parse_args()
    root, dest = args.archive.resolve(), args.output.resolve()
    require(not dest.exists() and not any(dest.is_relative_to(root.parent/k) for k in ("H120", "H124", root.name)),
            "use a new private report outside the archives")
    result = audit(root, args.history)
    print(result["history"], flush=True)
    journal.store(dest, result)
