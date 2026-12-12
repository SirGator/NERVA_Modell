"""H131. Compare demonstrations to recorded own ON/OFF spikes from three histories.

python -B -m intrinsic.phase_exposure H131 PRIVATE/exposure.json

Only training observations enter the external H129 nearest-neighbour diagnostic.
Old samples keep their original receptor counts, even when the new arm uses a
different encoder. Window and episode indices are zero-based. Resting phases
are reported separately and never used as features.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import math
import os
from pathlib import Path

import numpy as np

from observatory import journal
from .audit import require
from .binding_exposure import TARGETS, key_events, nearest, received, score
from .letter_optics import sensor
from .long_audit import checked_lines
from .phase_build import PROFILES, START
from .phase_check import phases, validate
from .pool_check import PIXELS, TICKS, TICK_US, WINDOW
from .terminal_audit import ATTENUATE, PORTS, pixels, read

OLD = (("H120", "shift", 8), ("H124", "fast", 8), ("H128", "aligned", 16))
HISTORIES = ("old", "new", "combined")


@dataclass
class Sample:
    info: dict
    spikes: np.ndarray


def residual(path, digest, tick):
    """Check that the remaining phase describes the recorded next crossing."""
    require(journal.fingerprint(path) == digest, "phase checkpoint changed")
    now = tick*TICK_US
    rests, paused = [], 0
    for anchor, phase, rate, emitted, due in phases(path, True, tick):
        remainder = phase+(now-anchor)*rate-emitted*1e6
        expected = anchor+math.ceil(((emitted+1)*1e6-phase)/rate) if rate else None
        require(anchor <= now and 0 <= remainder < 1e6 and expected == due and
                (due is None or due > now), "residual or prediction mismatch")
        rests.append(remainder/1e6)
        paused += int(rate == 0 and remainder > 0)
    return dict(tick=tick, nonzero=sum(x > 0 for x in rests), paused_nonzero=paused, max_cycles=max(rests))


def recording(root, name, arms, episodes, parent=None):
    folder = root/"train"
    meta = read(folder/"meta.json")
    study = read(root/"study.json")
    manifest = journal.fingerprint(folder/"meta.json")
    require(meta.get("completed") and (meta["protocol"], meta["role"], study["study"]) == (name, "train", name)
            and meta["study"] == journal.fingerprint(root/"study.json") and
            meta["hashes"]["actions.jsonl"] == journal.fingerprint(folder/"actions.jsonl"), "training archive")
    if parent is None:
        require(name == "H120", "unknown historical start")
        source = "shift/start.nvm"
        parent = study["artifacts"][source], [], 48
    else:
        source = "start.nvm"
        p = study["parent"]
        require((p["sha256"], p["last_action"], p["tick"]) == parent and
                study["artifacts"][source] == parent[0], "disconnected recording")
    if name == "H131":
        require(parent[2] == START and journal.fingerprint(root/source) == parent[0], "transfer state")
    else:
        audit = read(folder/"audit.json")
        require(audit["replayed"] and audit["manifest_sha256"] == manifest, "historical audit")

    runs = [r for r in meta["runs"] if r["arm"] in arms]
    require(len(runs) == 2*len(arms), "unexpected run count")
    offset = runs[0]["first"]
    # Hash the complete file, but decode only the requested branch or branches.
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"],
                         keep=lambda i: offset <= i < offset+len(arms)*episodes*16)
    require(len(rows) == len(arms)*episodes*16, "missing windows")
    physical = key_events(folder)
    events, samples, clocks = [], [], {}

    @lru_cache(maxsize=32)
    def checked(image, key):
        sensor(folder, dict(image=image, sensor=key))
        return key

    for j, run in enumerate(runs):
        arm, part = arms[j//2], j%2
        if not part:
            before, previous, tick = parent
            old = source
        first, count = j*episodes*8, episodes*8
        save = f"train/states/{arm}-{part}.nvm"
        require((run["first"], run["arm"], run["part"], run["count"], run["old"], run["before"],
                 run["previous"], run["tick"], run["save"]) ==
                (offset+first, arm, part, count, old, before, previous, tick, save), "branch origin")
        batch = rows[first:first+count]
        if name == "H131":
            validate(run, batch, False)
        for i, row in enumerate(batch):
            ep, slot = divmod(part*count+i, 16)
            role = "observe" if slot < 6 else "own"
            require((row["arm"], row["episode"], row["slot"], row["role"], row["executed"],
                     row["sent"], row["net"]["start"], row["net"]["end"]) ==
                    (arm, ep, slot, role, previous, [] if slot < 6 else row["net"]["keys"],
                     tick*TICK_US+1, tick*TICK_US+WINDOW), "window or action history")
            physical(row)
            previous, tick = row["sent"], tick+TICKS
            if not row["sent"] and not (name == "H131" and row["external"] and row["external"] != ["ret"]):
                continue
            key, = row["sent"] or row["external"]
            info = dict(id=f"{name}.{row['i']}", key=key, arm=arm, episode=ep, slot=slot, own=bool(row["sent"]))
            events.append(info)
            if slot == 15:
                info["excluded"] = "episode_end"
                continue
            nxt = batch[i+1]
            require(nxt["trial"] == row["trial"] and nxt["executed"] == row["sent"], "wrong follow-up")
            after = checked(nxt["image"], nxt["sensor"])
            if row["after"] != nxt["image"] and pixels(folder, row["after"]).translate(ATTENUATE) != pixels(folder, after):
                info["excluded"] = "sensor_drift"
                continue
            spikes = received(nxt["net"], row["sent"])
            info.update(before=checked(row["image"], row["sensor"]), after=after,
                        pulses=int(spikes.sum()), spike_hash=sha256(spikes.astype("<i4").tobytes()).hexdigest())
            samples.append(Sample(info, spikes))
        require(previous == run["pending"], "last copy")
        old, before = save, run["after"]
        if name == "H131" and arm.startswith("phase"):
            clocks[save] = residual(root/save, before, tick)
    reference = dict(manifest=manifest, journal=meta["hashes"]["journal.jsonl"], actions=meta["hashes"]["actions.jsonl"])
    return samples, events, (before, previous, tick), reference, clocks


def classify(query, prior, recent):
    """Identical H129 L1 rule for all histories, including an empty recent pool."""
    info = query.info
    require(not info["own"] and info["key"] in TARGETS and info["arm"] in PROFILES, "invalid query")
    require(all(x.info["own"] and x.info["arm"] in ("shift", "fast", "aligned") for x in prior),
            "wrong historical branch")
    require(all(x.info["own"] and x.info["arm"] == info["arm"] and x.info["episode"] < info["episode"]
                for x in recent), "other arm or future action")
    pool = prior+recent
    values = np.asarray([s.spikes for s in pool], dtype=np.int32).reshape(len(pool), 2*PIXELS)
    distances = np.abs(values-query.spikes).sum(axis=1, dtype=np.int64)
    indices = np.arange(len(pool))
    out = dict(id=info["id"], target=info["key"], episode=info["episode"], arm=info["arm"])
    for mode, subset in zip(HISTORIES, (indices[:len(prior)], indices[len(prior):], indices), strict=True):
        vote = nearest(pool, distances, subset)
        vote.update(pool=len(subset), target_count=sum(pool[i].info["key"] == info["key"] for i in subset))
        out[mode] = vote
    return out


def summary(queries):
    return {period: {mode: score([q for q in queries if k is None or q["episode"]//4 == k], mode)
                     for mode in HISTORIES} for period, k in (("all", None), ("first", 0), ("second", 1))}


def audit(root):
    prior, events, parent, refs = [], [], None, {}
    for name, old, n in OLD:
        samples, log, parent, refs[name], _ = recording(root.parent/name, name, (old,), n, parent)
        prior.extend(samples)
        events.extend(log)
    samples, log, _, refs["H131"], clocks = recording(root, "H131", PROFILES, 8, parent)
    events.extend(log)
    arms, queries = {}, []
    for arm in PROFILES:
        recent, scored = [], []
        demos = [e for e in log if e["arm"] == arm and not e["own"]]
        require(Counter(e["key"] for e in demos) == Counter({k: 4 for k in TARGETS}), "demonstrations")
        for episode in range(8):
            batch = [s for s in samples if s.info["arm"] == arm and s.info["episode"] == episode]
            scored.extend(classify(s, prior, recent) for s in batch if not s.info["own"])
            recent.extend(s for s in batch if s.info["own"])
        queries.extend(scored)
        arms[arm] = dict(own=len(recent), demonstrations=len(demos), scores=summary(scored))
        print(arm, [(m, v["hits"], v["wrong"], v["abstain"], v["target_seen"])
                    for m, v in arms[arm]["scores"]["all"].items()], flush=True)
    return dict(protocol="H131", diagnostic="exposure", references=refs, parent=parent[0],
                source=journal.fingerprint(Path(__file__)), ports=PORTS, events=events, queries=queries,
                history=dict(Counter(s.info["arm"] for s in prior)), residuals=clocks, arms=arms, scores=summary(queries))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, dest = args.archive.resolve(), args.output.resolve()
    require(not dest.exists() and not any(dest.is_relative_to(root.parent/k)
            for k in ("H120", "H124", "H128", root.name)), "new private output required")
    journal.store(dest, audit(root))
