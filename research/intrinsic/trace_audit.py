"""H141. Check the change of keyboard ownership, visible removal and all free actions."""
import argparse
from collections import defaultdict
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from .hundred import GIB
from .hundred_audit import exact
from .local_build import SHAPE
from .pool_audit import stats
from . import cue_prepare, drive_audit, local_audit, long_audit as history
from . import route_audit, terminal_audit as k, trace_replay as replay, trace_study as lab

SLOTS = lab.WINDOWS
START = lab.build.START


def verify_trial(folder, entry, rows, info, task, cue, events, last, peak):
    trial = entry["first"]//SLOTS
    start = info["parent"]
    guard, proc = entry["budget"], entry["info"]
    require(guard["previous_peak"] == peak and guard["raw_bytes"] == 46*k.N and
            guard["reserve"] == max(46*k.N+GIB, peak+256*2**20) and guard["disk"] >= 88*k.N+4*GIB and
            guard["available"] >= guard["reserve"]+6*GIB and 0 < proc["peak"] < guard["reserve"] and
            proc["bytes"] == (folder.parent/entry["save"]).stat().st_size, "memory guard")
    require(proc["header"] == dict(n=k.N, tick=START, seed=71) and last <= proc["start"] <= proc["ready"]
            and rows[-1]["captured"] <= proc["saving"] <= proc["finished"], "execution clock")
    prev, core, ever, when = start["last_action"], start["core"], start["ever"], proc["ready"]
    events.event("restore", [trial, 0, task], when, rows[0]["t"])
    events.event("handover", [trial, 0, "observe"], events.last+550000, rows[0]["t"])
    for slot, r in enumerate(rows):
        sent = r["net"]["keys"] if slot >= 2 else []
        ext = (cue if not slot else ["backspace"]) if slot < 2 and cue else []
        require((r["sent"], r["external"], r["executed"]) == (sent, ext, prev), "gate or copy")
        require(when <= r["t"] <= r["decided"] <= r["released"] <=
                r["captured"]-(480000 if sent == ["ret"] else 200000), "window clock")
        if sent or ext:
            events.tap(sent or ext, r["decided"], r["released"], "neuronal" if sent else "demo")
        prev, when = sent, r["captured"]
        require(r["net"]["local"]["coupled"] and
                all(r["net"]["local"][key] == 0 for key in ("up", "down", "formed", "removed")), "plasticity")
        core, ever = route_audit.check_net(r, START+32*slot, core, ever, True, shape=SHAPE, relay=True)
    require(entry["pending"] == prev, "pending key")
    return proc["finished"], max(proc["peak"], peak), dict(core=core, ever=ever, last_action=prev)


def reference(root, study):
    folder = root.parent/"H139/tests"
    require(journal.fingerprint(folder/"meta.json") == study["reference"], "changed reference")
    meta = k.read(folder/"meta.json")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    ref = {(r["arm"], r["episode"], r["slot"]): r for r in rows if r["slot"] < 2 and r["arm"] in lab.ARMS}
    require(len(ref) == 108, "comparison sample")
    return ref


def screen(batch, ref):
    drive_audit.continuity(batch)
    preview, shown, first = batch[:3]
    for r in batch[:2]:
        old = ref[r["arm"], r["episode"], r["slot"]]
        require(all(r[k] == old[k] for k in ("image", "sensor", "cue", "task", "executed"))
                and exact(r["net"], old["net"]), "changed response before removal")
    require(preview["image"] == shown["after"] == first["image"]
            and preview["sensor"] == first["sensor"] and not first["executed"]
            and (preview["image"] != shown["image"]) == bool(shown["cue"]), "failed removal")


def score_trial(batch):
    shown = batch[1]
    key = next(iter(shown["cue"]), None)
    slots = [next(iter(r["sent"]), None) for r in batch[2:]]
    taps = [x for x in slots if x is not None]
    internal = next(iter(shown["net"]["keys"]), None)
    visible = key is not None and batch[-1]["after"] == shown["image"]
    once = key is not None and taps == [key] and visible
    return dict(trial=shown["trial"], arm=shown["arm"], task=shown["task"], cue=key, slots=slots,
                internal=internal, matched=key is not None and internal == key, visible=visible, once=once,
                first=key is not None and slots[0] == key, silent=not taps, pauses=slots.count(None),
                erased=slots.count("backspace"), free_spikes=sum(sum(r["net"]["motor"]) for r in batch[2:]),
                unchanged=all(r["image"] == r["after"] for r in batch[2:]))


def summarize(group):
    letters = group[:-1]
    require(tuple(t["cue"] for t in group) == (*k.PORTS[:26], None), "cue order")
    counts = {key: sum(t[key] for t in letters) for key in
              ("matched", "visible", "once", "first", "silent", "pauses", "erased", "free_spikes", "unchanged")}
    counts.update(correct=[t["cue"] for t in letters if t["once"]],
                  shown=[t["cue"] for t in letters if t["matched"]],
                  actions={t["cue"]: t["slots"] for t in letters if not t["silent"]},
                  empty=group[-1]["slots"])
    return counts


def compare_prompt(folder, left, right):
    inside, outside = [], []
    require(len(left) == len(right) == SLOTS, "paired length")
    for x, y in zip(left, right, strict=True):
        require(x["executed"] == y["executed"] and x["cue"] == y["cue"], "unmatched history")
        a, b = (np.frombuffer(k.pixels(folder, r["sensor"]), np.uint8) for r in (x, y))
        changed = (a != b).reshape(800, 1280, 3).any(axis=2)
        n = int(np.count_nonzero(changed[80:135]))
        inside.append(n)
        outside.append(int(np.count_nonzero(changed))-n)
        if x["sent"] != y["sent"]:
            return dict(cue=x["cue"], first=x["slot"], inside=inside, outside=outside)
    return dict(cue=left[0]["cue"], first=None, inside=inside, outside=outside)


def audit(root, setup, quick):
    folder = root/"tests"
    study, meta = lab.verify(root), k.read(folder/"meta.json")
    iso, bands, _, _ = cue_prepare.setup(root.parent/"H136")
    require(meta.get("completed") and (meta["protocol"], meta["role"], meta["iso"]) == ("H141", "tests", iso)
            and meta["study"] == journal.fingerprint(root/"study.json") and sorted(meta["devices"]) == k.DEVICES
            and meta["setup"] == journal.fingerprint(root.parent/"H136/setup/meta.json"), "provenance")
    require(meta["sources"] == {p: journal.fingerprint(Path(__file__).parent/p) for p in lab.SOURCES}
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                                 ("guest.mp4", "journal.jsonl", "clock.jsonl", "actions.jsonl")}, "sources")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 324 and len(meta["runs"]) == 54, "trial count")
    ref = reference(root, study)
    events = k.Events(folder, meta["clock"])
    last, peak = meta["clock"], 0
    groups, expected, pairs = defaultdict(list), {}, []
    for entry, condition in zip(meta["runs"], lab.schedule(), strict=True):
        arm, ep, trial, task, cue = condition
        batch = rows[trial*SLOTS:(trial+1)*SLOTS]
        replay.validate(study, entry, batch, condition)
        last, peak, end = verify_trial(folder, entry, batch, study, task, cue, events, last, peak)
        expected[entry["save"]] = end
        screen(batch, ref)
        groups[arm].append(score_trial(batch))
        if arm == "quiet":
            other = rows[ep*SLOTS:(ep+1)*SLOTS]
            pair = compare_prompt(folder, other, batch)
            require(all(pair["inside"]) and not any(pair["outside"]), "change outside instruction")
            pairs.append(pair)
    events.finish()
    require(set(expected) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "state files")
    screens = k.images(folder, rows, bands)
    require(screens["matching_task_band"] == len(rows), "task visibility")
    camera = k.camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"], (r["decided"] for r in rows))
    arms = {}
    for arm, group in groups.items():
        subset = [r for r in rows if r["arm"] == arm]
        own = stats([r for r in subset if r["role"] == "own"])
        arms[arm] = dict(trials=group, score=summarize(group), all_windows=stats(subset), own=own)
        print(arm, arms[arm]["score"], flush=True)
    matched = list(zip(groups["damped"][:-1], groups["quiet"][:-1], strict=True))
    out = dict(protocol="H141", role="tests", manifest_sha256=journal.fingerprint(folder/"meta.json"),
               arms=arms, peak_acquisition=peak, camera=camera, screens=screens, windows=len(rows),
               trials=len(meta["runs"]), pairs=pairs, joint=sum(a["once"] and b["silent"] for a,b in matched),
               equal=sum(a["slots"] == b["slots"] for a,b in matched), replayed=False)
    if not quick:
        require(out == k.read(folder/"audit-quick.json"), "quick audit changed")
        checks = {m: replay.receipts(setup/m, m, meta["runs"], rows) for m in ("replay", "sensory", "motors")}
        endpoints = {}
        for run in meta["runs"]:
            path = run["save"]
            end = local_audit.state(root, path, run["after"], "coupled", START+32*SLOTS, run["pending"])
            require(all(end[k] == v for k, v in expected[path].items())
                    and end["weights"] == study["parent"]["weights"], "core end")
            endpoints[path] = end
        out.update(replayed=True, endpoints=endpoints, suppressed=[r["blocked"] for r in checks["sensory"]],
                   muted=[r["muted"] for r in checks["motors"]], peak=max(r["peak"] for r in checks["replay"]))
    journal.store(folder/("audit-quick.json" if quick else "audit.json"), out)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("checks", type=Path)
    cli.add_argument("--quick", action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(), args.checks.resolve(), args.quick)
