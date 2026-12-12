"""H114 post hoc. Recorded own-action copies vs actual visual traffic.

python3 -B -m intrinsic.pool_actions H114 PRIVATE_OUTPUT.json

Count co-deliveries, without reconstructing the recurrent core. A hit is an
arrival at one or more of a key's 128 copy receivers. Other ports are spatial
controls on the very same recorded spikes. No alternate action is simulated.
"""
import argparse
from collections import Counter
from functools import lru_cache
import json
import os
from pathlib import Path

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .letter_optics import sensor
from .long_weights import receivers
from .pool_check import CHANNELS, PIXELS, SIDE, rates
from .rounding import GOLDEN, MASK, mix64
from .terminal_audit import PORTS, SEED, TICKS, read

ARMS = ("light", "dim", "mixed", "frozen")
P = len(PORTS)


def contacts():
    ids = np.stack([receivers(k) for k in range(P)])
    require(ids.shape == (P, 128) and np.unique(ids).size == ids.size, "copy receiver overlap")
    h = mix64(ids.astype(np.uint64) + np.uint64(SEED*GOLDEN & MASK))
    out = []
    dy, dx = np.indices((4, 4), dtype=np.uint64).reshape(2, 16)
    for plane in range(3):
        x = (4*(h & 15) + ((h >> (24+4*plane)) & 3))[..., None]
        y = (4*((h >> 4) & 15) + ((h >> (26+4*plane)) & 3))[..., None]
        out.append(plane*PIXELS + SIDE*((y+dy) % SIDE) + (x+dx) % SIDE)
    return np.stack(out).astype(int)


def cursor(rgb):
    # Terminal cell geometry from H109. Only a unique, completely white
    # 10x19 block in the possible input cells is accepted as a cursor.
    block = rgb[264:644, 381:481].reshape(20, 19, 10, 10, 3)
    found = np.argwhere((block == 51).all(axis=(1, 3, 4)))
    if len(found) == 1:
        y, x = map(int, found[0])
        return [381+10*x, 264+19*y]


def optical(before, after, arm, wiring):
    (a, old), (b, new) = before, after
    y, x = np.where(np.any(a != b, axis=2))
    ends = np.arange(1, SIDE+1)*800//SIDE
    tiles = np.searchsorted(ends, y, side="right")*SIDE+x//20
    hz, _ = rates(new, old, arm)
    moved = hz[0] != rates(old, None, arm)[0][0]
    require(np.all(np.isin(np.flatnonzero(moved), tiles)), "gray change without pixel change")
    starts = [cursor(a), cursor(b)]
    area = (381 <= x) & (x < 481) & (264 <= y) & (y < 644)
    line = moved.copy()
    line[tiles[~area]] = False
    strict = line.copy()
    if None in starts:
        strict[:] = False
    else:
        for u, v in starts:
            # Drop every affected channel touching either cursor rectangle,
            # including any co-located character. Never edit the sensor data.
            row = np.searchsorted(ends, np.arange(v, v+19), side="right")
            strict[SIDE*row[:, None]+np.arange(u, u+10)//20] = False
    # Potential access before sampling. Count contacts to a changed brightness
    # rate or a currently positive transient rate, and the distinct destinations.
    enabled = np.stack((moved, hz[1] > 0, hz[2] > 0)).ravel()[wiring]
    geometry = {}
    for label, active in zip(("b_moved", "on", "off", "change"),
                             (*enabled, enabled[1:].sum(axis=0)), strict=True):
        geometry[label] = dict(contacts=active.sum(axis=(1, 2)).tolist(),
                               cells=active.any(axis=2).sum(axis=1).tolist())
    info = dict(changed=len(x), top=int((y < 135).sum()), outside=int((~area).sum()), geometry=geometry,
                cursors=starts, moved=int(moved.sum()), line=int(line.sum()), strict=int(strict.sum()))
    return info, (moved, line, strict)


def deliveries(net, copied, wiring, masks):
    """First tick and whole-window impulse counts by channel, then by receiver."""
    events = np.zeros((2, CHANNELS), dtype=np.int16)
    first = np.full(CHANNELS, TICKS)
    require(len(net["visual_trace"]) == TICKS, "missing tick")
    for t, (trace, batch) in enumerate(zip(net["visual_trace"], net["bins"], strict=True)):
        require(batch["copy"] == [t == 0 and k == copied for k in PORTS], "wrong copy or timing")
        previous, totals = -1, [0]*3
        for ch, n in trace:
            require(previous < ch < CHANNELS and 1 <= n <= 10, "channel order or refractory count")
            first[ch] = min(first[ch], t)
            events[1, ch] += n
            totals[ch//PIXELS] += n
            previous = ch
        require(totals == batch["planes"], "plane totals")
        if t == 0:
            events[0] = events[1]
    b, on, off = events[:, wiring].transpose(1, 0, 2, 3, 4)
    k = PORTS.index(copied)
    results = {}

    def add(name, values, fields):
        # Aggregate across contacts, keeping receiver identities for the union.
        arrived = values.sum(axis=-1)
        ticks = first[fields]
        earliest = int(ticks.min(initial=TICKS))
        results[name] = dict(first=None if earliest == TICKS else earliest,
                             cells=np.count_nonzero(arrived, axis=-1).tolist(),
                             pulses=arrived.sum(axis=-1).tolist())

    for p, values in enumerate((b, on, off)):
        add(("b", "on", "off")[p], values, wiring[p, k])
    add("change", on+off, wiring[1:, k])
    for label, mask in zip(("moved", "line", "strict"), masks, strict=True):
        active = mask[wiring % PIXELS]
        add("b_"+label, b*active[0], wiring[0, k][active[0, k]])
        add("change_"+label, on*active[1]+off*active[2], wiring[1:, k][active[1:, k]])
    return results


def summarize(samples):
    rows = [s for s in samples if "panels" in s]
    result = dict(own=len(samples), excluded=dict(Counter(s["excluded"] for s in samples if "excluded" in s)),
                  paired=len(rows), presses=dict(Counter(s["key"] for s in rows)))
    if not rows:
        return result
    result.update(repeated=sum(s["repeated"] for s in rows),
                  distinct=len({(s["key"], s["before"], s["after"]) for s in rows}),
                  no_change=sum(s["changed"] == 0 for s in rows), top=sum(s["top"] > 0 for s in rows),
                  unknown_cursor=sum(None in s["cursors"] for s in rows),
                  input_area=sum(s["line"] > 0 for s in rows), strict=sum(s["strict"] > 0 for s in rows),
                  letters=sum(len(s["key"]) == 1 for s in rows))
    correct = np.arange(P)[None, :] == np.array([PORTS.index(s["key"]) for s in rows])[:, None]
    result["geometry"] = {}
    for name in rows[0]["geometry"]:
        values = np.array([s["geometry"][name]["cells"] for s in rows])
        result["geometry"][name] = dict(own=int(np.count_nonzero(values[correct])),
                                        peers=int(np.count_nonzero(values[~correct])))
    for name in rows[0]["panels"]:
        values = [s["panels"][name] for s in rows]
        group = result[name] = dict(first=dict(Counter(v["first"] for v in values if v["first"] is not None)))
        for t, tag in enumerate(("t0", "full")):
            cells = np.array([v["cells"][t] for v in values])
            pulses = np.array([v["pulses"][t] for v in values])
            stats = group[tag] = {}
            for side, mask in (("own", correct), ("peers", ~correct)):
                stats[side] = dict(n=int(mask.sum()), hits=int(np.count_nonzero(cells[mask])),
                                   cells=int(cells[mask].sum()), pulses=int(pulses[mask].sum()))
    return result


def audit(root):
    folder = root/"train"
    meta = read(folder/"meta.json")
    require((meta["protocol"], meta["role"]) == ("H114", "train") and meta["completed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and all(meta["hashes"][n] == journal.fingerprint(folder/n)
                    for n in ("journal.jsonl", "actions.jsonl")), "incomplete training or altered record")
    with (folder/"actions.jsonl").open() as stream:
        taps = iter([r for r in map(json.loads, stream) if r["origin"] == "neuronal"])
    rows = list(journal.entries(folder))
    require(len(rows) == 512, "training size")

    @lru_cache(maxsize=3)
    def frame(image, key):
        rgb = sensor(folder, dict(image=image, sensor=key))
        return rgb, sensory_audit.features(rgb, SIDE)["gray"]

    wiring, samples = contacts(), []
    silent = Counter()
    for i, row in enumerate(rows):
        arm, episode, slot = row["arm"], row["episode"], row["slot"]
        require((arm, episode, slot) == (ARMS[i//128], i//16 % 8, i % 16)
                and row["role"] == ("observe" if slot < 6 else "own")
                and row["sent"] == ([] if slot < 6 else row["net"]["keys"]), "training schedule")
        if slot < 6:
            continue
        require(not row["external"], "unexpected teacher")
        if not row["sent"]:
            silent[arm] += 1
            continue
        key, = row["sent"]
        down, up = next(taps), next(taps)
        require(down["type"] == up["type"] == "keys" and down["values"] == [key] and up["values"] == []
                and row["decided"] <= down["t"] < up["t"] <= row["released"], "physical key")
        action = dict(i=i, arm=arm, episode=episode, slot=slot, key=key, before=row["sensor"],
                      repeated=slot > 6 and rows[i-1]["sent"] == [key])
        samples.append(action)
        if slot == 15:
            action["excluded"] = "episode_end"
            continue
        nxt = rows[i+1]
        require(nxt["executed"] == [key] and nxt["trial"] == row["trial"]
                and nxt["net"]["start"] == row["net"]["end"]+1, "key copy or episode")
        if nxt["image"] != row["after"]:
            action["excluded"] = "screen_drift"
            continue
        info, masks = optical(frame(row["image"], row["sensor"]), frame(nxt["image"], nxt["sensor"]), arm, wiring)
        action.update(after=nxt["sensor"], **info, panels=deliveries(nxt["net"], key, wiring, masks))
    require(next(taps, None) is None and silent.total()+len(samples) == 320, "tap count")
    groups = {a: summarize([s for s in samples if s["arm"] == a]) for a in ARMS}
    return dict(manifest=journal.fingerprint(folder/"meta.json"), journal=meta["hashes"]["journal.jsonl"],
                ports=PORTS, order=["t0", "full"], silent=dict(silent), groups=groups, samples=samples)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    os.umask(0o077)
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive and prior output")
    result = audit(args.archive.resolve())
    with args.output.open("x") as stream:
        json.dump(result, stream, allow_nan=False)
