"""H124. Verify continued training, held motor currents, GUI actions and blind replay."""
import argparse
import os
from pathlib import Path

import numpy as np

from observatory import journal
from .audit import require
from . import long_audit as history, regulate_build as build, terminal_audit as k
from .route_audit import population, setup, state, validate_run
from .route_regulation import motors
from .terminal_audit import N, read

TRAIN = ("baseline", "medium", "fast")


def trace(root, run, start, end, rows, test):
    initial = motors(root/run["old"], start["sha256"], start["tick"], N)
    final = motors(root/run["save"], end["sha256"], end["tick"], N)
    initial_current = np.array([m["intrinsic_current"] for m in initial], np.float32)
    final_current = np.array([m["intrinsic_current"] for m in final], np.float32)
    current = np.array([b["current"] for r in rows for b in r["net"]["bins"]], np.float32)
    require(current.shape == (32*len(rows), 29) and np.all(abs(current) <= 25) and
            np.array_equal(current[-1], final_current), "recorded current or bounds")
    ticks = np.arange(start["tick"]+1, end["tick"]+1)
    active = not test and run["arm"] != "baseline"
    legal = (ticks-build.START) % 10 == 0 if active else np.zeros(len(ticks), dtype=bool)
    changed = (current != np.vstack((initial_current, current[:-1]))).any(axis=1)
    require(not changed[~legal].any() and (not active or changed.any()), "maintenance clock")
    for a, b in zip(initial, final, strict=True):
        if active:
            require(b["last_homeostasis_update"] == int(ticks[legal][-1])*10_000, "missing local update")
        else:
            require(all(a[key] == b[key] for key in ("intrinsic_current", "last_homeostasis_update", "structural_drive")),
                    "maintenance while inactive")
    return dict(changed_ticks=int(changed.sum()), events_per_neuron=int(legal.sum()),
                low=float(current.min()), high=float(current.max()), final_mean=float(final_current.mean()),
                final_low=float(final_current.min()), final_high=float(final_current.max()))


def audit(root, phase, quick):
    folder, source = root/phase, Path(__file__).parent
    study, meta = read(root/"study.json"), read(folder/"meta.json")
    test = phase == "tests"
    prior = root.parent/"H120"
    parent = read(prior/"train/audit.json")
    iso, bands, mask, _ = setup(prior)
    setups = [root.parent/k/"setup/meta.json" for k in ("H105", "H108")] + [prior/"setup/meta.json"]
    bands.append(k.pixels(setups[0].parent, read(setups[0])["entries"][0]["before"])[k.BAND])
    require(len(set(bands)) == 11, "no distinct blank preview")
    require(meta.get("completed") and (meta["protocol"], meta["role"], meta["iso"]) == ("H124", phase, iso)
            and sorted(meta["devices"]) == k.DEVICES and meta["setup"] == [journal.fingerprint(p) for p in setups]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and study["study"] == "H124" and study["parent"] == parent["endpoints"][build.PARENT]
            and study["training"] == parent["manifest_sha256"] == journal.fingerprint(prior/"train/meta.json")
            and study["reference"] == journal.fingerprint(prior/"study.json") and parent["replayed"]
            and study["rates"] == build.RATES and study["plan"] == journal.fingerprint(source/"H124.md")
            and study["builder"] == journal.fingerprint(source/"regulate_build.py"), "provenance")
    require(meta["sources"] == {p: journal.fingerprint(source/p) for p in ("route_study.py", "regulate_study.py", "H124.md",
                                "regulate_build.py", "exposure.py", "hundred.py", "route_desk.py", "terminal_study.py")}
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                                   ("guest.mp4", "journal.jsonl", "clock.jsonl", "actions.jsonl")}, "sources")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == (162 if test else 384), "wrong number of windows")
    require(study["artifacts"]["start.nvm"] == study["parent"]["sha256"] ==
            journal.fingerprint(prior/build.PARENT), "parent identity")
    record = state(root, "start.nvm", study["parent"]["sha256"], "shift",
                   build.START, study["parent"]["last_action"])
    require(record == study["parent"], "initial state")
    states = {"start.nvm": record}
    for p in build.RATES:
        require(study["records"][p]["sources"] == build.hashes(build.generate(root, p)), "source identity")
        for name in ("balanced", "hold"):
            path = p+"/"+name
            require(study["artifacts"][path] == journal.fingerprint(root/path), "artifact identity")
    if test:
        parent = read(root/"train/audit-quick.json")
        require(parent["manifest_sha256"] == journal.fingerprint(root/"train/meta.json"), "training archive")
        states.update(parent["endpoints"])
        refs = [set(line) for line in parent["demo_line_hashes"]]
    else:
        refs = k.demos(folder, rows)
    events = k.Events(folder, meta["clock"])
    arms = TRAIN
    last, peak = meta["clock"], 0
    endpoints, currents = {}, {}
    parts, count = (6, 9) if test else (2, 64)
    require(len(meta["runs"]) == len(arms)*parts, "run count")
    for j, run in enumerate(meta["runs"]):
        arm, part = arms[j//parts], j % parts
        binary = arm+("/hold" if test else "/balanced")
        old = "start.nvm" if not test and part == 0 else f"train/states/{arm}-{1 if test else 0}.nvm"
        save = f"{phase}/states/{arm}-{part}.nvm"
        start = states[old]
        require((run["first"], run["arm"], run["part"], run["binary"], run["count"], run["old"],
                 run["before"], run["save"], run["tick"], run["previous"]) ==
                (j*count, arm, part, binary, count, old, start["sha256"], save, start["tick"], start["last_action"]),
                f"branch {j}")
        end = state(root, save, run["after"], "shift", run["tick"]+32*count, run["pending"])
        last, peak = validate_run(root, folder, run, start, end, rows[j*count:(j+1)*count], events, last, peak)
        currents[save] = trace(root, run, start, end, rows[j*count:(j+1)*count], test)
        states[save] = endpoints[save] = end
    events.finish()
    require(set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "unattached state")
    views = [dict(r, task=10) if test and r["episode"] >= 4 and r["slot"] == 0 else r for r in rows]
    screens = k.images(folder, views, bands)
    require(screens["matching_task_band"] == len(rows), "document not visible throughout")
    camera = k.camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"], (r["decided"] for r in rows))
    groups = {arm: population(folder, [r for r in rows if r["arm"] == arm], refs, mask) for arm in arms}
    out = dict(protocol="H124", currents=currents, role=phase, manifest_sha256=journal.fingerprint(folder/"meta.json"),
               endpoints=endpoints, peak_acquisition=peak, camera=camera, screens=screens, arms=groups,
               demo_line_hashes=[sorted(v) for v in refs], windows=len(rows), trials=len(rows)//(9 if test else 16),
               primary=sum(v["primary"] for v in groups.values()), replayed=False)
    print("verified", phase, len(rows), out["primary"], "/", out["trials"], flush=True)
    if not quick:
        out["peak"] = k.replay(root, phase, study, meta, rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"), out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("phase", choices=("train", "tests"))
    cli.add_argument("--quick", action="store_true")
    args = cli.parse_args()
    os.umask(0o077)
    audit(args.archive.resolve(), args.phase, args.quick)
