"""H116. Post hoc spatial access to H114 change channels at fixed exposure.

python3 -B -m intrinsic.pool_coverage H114 PRIVATE_DIRECTORY

Construct all 29-port tables without reading a single image or response.
Then project the observed H114 mixed sensor traces onto those geometries.
No action, current, recurrent state or counterfactual behavior is generated.
"""
import argparse
from hashlib import sha256
import json
import math
import os
from pathlib import Path

import numpy as np

from observatory import journal
from .audit import require
from .long_weights import CONTACTS, receivers
from .pool_check import PIXELS, SIDE
from .rounding import GOLDEN, MASK, mix64
from .terminal_audit import N, PORTS, SEED, TICKS, read

P, REGION, BLOCKS = len(PORTS), N//8, PIXELS//16
NAMES = ("original", "random", "aligned", "shifted")


def code(ids):
    return mix64(ids.astype(np.uint64) + np.uint64(SEED*GOLDEN & MASK))


def strata(ids):
    """Keep region and the downstream polarity of the receiving cell."""
    return (2*(ids//REGION)+(ids % 5 == 0)).astype(int)


def match(candidates, quota):
    """Match 256 blocks to 16 capacitated strata, breaking ties by ID."""
    occupants = [[] for _ in quota]

    def place(block, seen):
        for group in candidates[block]:
            if len(occupants[group]) < quota[group]:
                occupants[group].append(block)
                return True
        # Reroute an existing block via a different stratum to open a slot.
        for group in candidates[block]:
            if group in seen:
                continue
            seen.add(group)
            for j, other in enumerate(occupants[group]):
                if place(other, seen):
                    occupants[group][j] = block
                    return True
        return False

    for c in sorted(range(BLOCKS), key=lambda i: (len(candidates[i]), i)):
        require(place(c, set()), "no complete block assignment")
    result = np.empty(BLOCKS, dtype="<u4")
    for group, blocks in enumerate(occupants):
        for c in blocks:
            result[c] = candidates[c][group]
    return result


def structured(ids, quota, delta):
    h = code(ids)
    on, off = (h >> 28) & 15, (h >> 32) & 15
    valid = (on ^ off) == delta
    counts = np.bincount((256*on[valid]+(h[valid] & 255)).astype(int), minlength=4096)
    stats = dict(candidates=int(counts.sum()), minimum=int(counts.min()), maximum=int(counts.max()))
    used = np.zeros(N, dtype=bool)
    out = np.empty((P, BLOCKS), dtype="<u4")
    for k in range(P):
        selection = valid & (on == k % 16) & ~used[ids]
        available = ids[selection]
        options = [{} for _ in range(BLOCKS)]
        for c, g, i in zip(h[selection] & 255, strata(available), available, strict=True):
            options[c].setdefault(g, i)
        out[k] = match(options, quota[k])
        used[out[k]] = True
    return out, stats


def tables(motors):
    original = np.stack([receivers(k) for k in range(P)]).astype("<u4")
    require(len(np.unique(motors)) == P*256 and len(np.unique(original)) == P*128
            and not np.intersect1d(motors, original).size, "original IDs")
    eligible = np.ones(N, dtype=bool)
    eligible[motors] = eligible[original] = False
    ids = np.flatnonzero(eligible)
    quota = 2*np.stack([np.bincount(s, minlength=16) for s in strata(original)])
    require(np.all(quota.reshape(P, 8, 2).sum(axis=2) == 32), "regional quotas")
    rng = np.random.default_rng(SEED)
    random = np.empty((P, BLOCKS), dtype="<u4")
    groups = strata(ids)
    slots = np.stack([np.repeat(np.arange(16), q) for q in quota])
    for g in range(16):
        random[slots == g] = rng.choice(ids[groups == g], size=quota[:, g].sum(), replace=False)
    aligned, a = structured(ids, quota, 0)
    shifted, b = structured(ids, quota, 10)
    for t in (random, aligned, shifted):
        require(eligible[t].all() and np.unique(t).size == t.size
                and np.array_equal(np.sort(strata(t)), slots), "invalid receiver set")
    return dict(zip(NAMES, (original, random, aligned, shifted), strict=True)), ids, quota, dict(aligned=a, shifted=b)


def anchors(h, p):
    phase = (h >> (24+4*p)) & 15
    x = 4*(h & 15)+(phase & 3)
    y = 4*((h >> 4) & 15)+(phase >> 2)
    return x.astype(int), y.astype(int)


def wiring(ids, name):
    h = code(ids)
    dy, dx = np.indices((4, 4)).reshape(2, 16)
    fields, coverage = [], {}
    for p, label in enumerate(("b", "on", "off")):
        x, y = anchors(h, p)
        bins = SIDE*((y[..., None]+dy) % SIDE)+(x[..., None]+dx) % SIDE
        counts = np.stack([np.bincount(v.ravel(), minlength=PIXELS) for v in bins])
        coverage[label] = np.count_nonzero(counts, axis=1).tolist()
        if p and name in NAMES[2:]:
            q = np.arange(P)[:, None] % 16
            if p == 2 and name == "shifted":
                q ^= 10
            require(np.all((h & 255) == np.arange(BLOCKS)) and np.all(((h >> (24+4*p)) & 15) == q)
                    and np.all(counts == 1), "phase or coverage")
        fields.append(bins)
    # Equal spatial coordinates arriving at the same receiver on either plane.
    overlap = (fields[1][..., None] == fields[2][..., None, :]).any(axis=-1).sum(axis=-1)
    if name in NAMES[2:]:
        require(np.all(overlap == (16 if name == "aligned" else 4)), "spatial overlap")
    coverage["overlap_histogram"] = np.bincount(overlap.ravel(), minlength=17).tolist()
    coverage["sha256"] = sha256(ids.tobytes()).hexdigest()
    return np.stack(fields[1:]), coverage


def arrivals(spikes, wiring):
    on, off = [spikes[p, bins].sum(axis=-1) for p, bins in enumerate(wiring)]
    return dict(pulses=(on+off).sum(axis=1).tolist(), cells=np.count_nonzero(on+off, axis=1).tolist(),
                both=np.count_nonzero((on > 0) & (off > 0), axis=1).tolist())


def random_hit(ids, quota):
    """Marginal probability of >=1 receiving cell in a random port, conditional on a trace."""
    h, groups = code(ids), strata(ids)
    locations = [anchors(h, p) for p in (1, 2)]
    sizes = np.bincount(groups).tolist()

    def chance(spikes, k):
        active = np.zeros(len(ids), dtype=bool)
        for plane, (x, y) in zip(spikes, locations, strict=True):
            raster = plane.reshape(SIDE, SIDE) > 0
            reachable = np.logical_or.reduce([np.roll(raster, (-dy, -dx), (0, 1))
                                               for dy in range(4) for dx in range(4)])
            active |= reachable[y, x]
        hits = np.bincount(groups[active], minlength=16).tolist()
        return 1-math.prod(math.comb(n-m, r)/math.comb(n, r)
                           for n, m, r in zip(sizes, hits, quota[k].tolist(), strict=True))
    return chance


def traces(root):
    folder = root/"train"
    prior = read(root.parent/"setup-H114/actions.json")
    meta = read(folder/"meta.json")
    require(meta["protocol"] == "H114" and meta["role"] == "train" and meta["completed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and prior["manifest"] == journal.fingerprint(folder/"meta.json") and prior["ports"] == list(PORTS)
            and prior["journal"] == meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl"),
            "expected H114 actions and journal")
    rows = [r for r in journal.entries(folder) if r["arm"] == "mixed"]
    samples = [s for s in prior["samples"] if s["arm"] == "mixed"]
    require(len(rows) == 128 and [r["i"] for r in rows if r["sent"]] == [s["i"] for s in samples]
            and len(samples) == 17, "missing own actions")
    for s in samples:
        i, key = s["i"], s["key"]
        row, nxt = rows[i-256:i-254]
        net = nxt["net"]
        require(row["role"] == nxt["role"] == "own" and row["trial"] == nxt["trial"]
                and row["sent"] == nxt["executed"] == [key] and row["after"] == nxt["image"]
                and (row["sensor"], nxt["sensor"]) == (s["before"], s["after"])
                and len(net["visual_trace"]) == TICKS, "action history")
        spikes = np.zeros((TICKS, 2, PIXELS), dtype=np.int16)
        for t, (log, block) in enumerate(zip(net["visual_trace"], net["bins"], strict=True)):
            require(block["copy"] == [t == 0 and k == key for k in PORTS], "copy mismatch")
            for ch, v in log:
                if ch >= PIXELS:
                    spikes[t, ch//PIXELS-1, ch % PIXELS] += v
            require(spikes[t].sum(axis=1).tolist() == block["planes"][1:], "plane mismatch")
        yield s, (spikes[0], spikes.sum(axis=0))


def run(root, out):
    study = read(root/"study.json")
    h108 = read(root.parent/"H108/study.json")
    path = root.parent/"setup-H107/contacts.bin"
    require(study["parent"] == h108["artifacts"]["start.nvm"] and h108["table"] == 3
            and h108["contacts"] == journal.fingerprint(path) == CONTACTS, "motor source identity")
    choices, ids, quota, candidates = tables(np.fromfile(path, dtype="<u4").reshape(4, P, 256)[3])
    fields, coverage = {}, {}
    for name, table in choices.items():
        fields[name], coverage[name] = wiring(table, name)
    chance = random_hit(ids, quota)
    events = []
    for sample, intervals in traces(root):
        key = sample["key"]
        k = PORTS.index(key)
        event = dict(i=sample["i"], key=key)
        for t, spikes in enumerate(intervals):
            data = {n: arrivals(spikes, f) for n, f in fields.items()}
            for label in ("cells", "pulses"):
                require(data["original"][label] == sample["panels"]["change"][label][t],
                        "H114 access mismatch")
            total = int(spikes.sum())
            require(all(data[n]["pulses"] == [total]*P for n in NAMES[2:]), "inexact delivery")
            event[("t0", "full")[t]] = dict(sensor=total, random_probability=chance(spikes, k), tables=data)
        events.append(event)
    summary = {}
    for tag in ("t0", "full"):
        samples = [e[tag] for e in events]
        group = summary[tag] = dict(sensor=sum(v["sensor"] for v in samples),
                                    expected_random_hits=sum(v["random_probability"] for v in samples))
        own = np.arange(P) == np.array([PORTS.index(e["key"]) for e in events])[:, None]
        for n in NAMES:
            item = group[n] = {}
            for category, mask in (("own", own), ("peers", ~own)):
                sums = {field: np.array([s["tables"][n][field] for s in samples])[mask]
                        for field in ("cells", "pulses", "both")}
                item[category] = dict(n=int(mask.sum()), hits=int(np.count_nonzero(sums["cells"])),
                                      **{k: int(v.sum()) for k, v in sums.items()})
    result = dict(ports=PORTS, seed=SEED, numpy=np.__version__, motor_sources=CONTACTS, dims=study["dims"],
                  training=journal.fingerprint(root/"train/meta.json"), candidates=candidates,
                  coverage=coverage, events=events, summary=summary)
    out.mkdir(exist_ok=True)
    for n in NAMES:
        with (out/(n+".bin")).open("xb") as stream:
            stream.write(choices[n].tobytes())
    with (out/"coverage.json").open("x") as stream:
        json.dump(result, stream, allow_nan=False)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    os.umask(0o077)
    require(not args.output.resolve().is_relative_to(args.archive.resolve()), "preserve archive")
    print(json.dumps(run(args.archive.resolve(), args.output.resolve())["summary"], indent=2))
