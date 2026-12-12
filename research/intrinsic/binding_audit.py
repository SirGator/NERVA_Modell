"""H128. Check observer-only demonstrations, held-out tests and independent restores."""
import argparse
import os
from pathlib import Path

import numpy as np

from observatory import journal
from .audit import require
from . import binding_prepare as prep, long_audit as history, terminal_audit as k
from . import route_audit as ref
from .pool_audit import stats
from .regulate_audit import trace
from .terminal_audit import N, read

TRAIN = ("aligned", "crossed", "fixed", "fixed_cross")
TEST = ("start", "aligned8", "aligned16", "crossed8", "crossed16", "fixed8", "fixed16",
        "fixed_cross8", "fixed_cross16")


def verify_run(folder, run, start, end, rows, events, last, peak, *,
               lessons=16, questions=(8, 9, 10, 11), check_net=ref.check_net):
    test = folder.name == "tests"
    info, guard = run["info"], run["budget"]
    require(guard["previous_peak"] == peak and guard["raw_bytes"] == 46*N and
            guard["reserve"] == max(46*N+ref.hundred.GIB, peak+256*2**20) and
            guard["available"] >= guard["reserve"]+6*ref.hundred.GIB and guard["disk"] >= 88*N+4*ref.hundred.GIB and
            0 < info["peak"] < guard["reserve"] and info["bytes"] == (folder.parent/run["save"]).stat().st_size,
            "resources")
    require(info["header"] == dict(n=N, tick=start["tick"], seed=71) and last <= info["start"] <= info["ready"]
            and rows[-1]["captured"] <= info["saving"] <= info["finished"], "model clock")
    fixed = run["binary"].endswith("/hold")
    echo, core, ever, when = start["last_action"], start["core"], start["ever"], info["ready"]
    for local, r in enumerate(rows):
        i = run["first"]+local
        trial, slot = divmod(i, 17 if test else 16)
        ep = trial % (len(questions) if test else lessons)
        task = questions[ep] if test else (8, 9, 9, 8)[ep % 4]
        role = ("preview" if slot == 0 else "own") if test else ("observe" if slot < 6 else "own")
        demo = -1
        if role == "observe":
            demo = (9-task) if run["arm"] in ("crossed", "fixed_cross") else (task-8)
        shown = k.COMMANDS[demo][slot:slot+1] if demo >= 0 else []
        require((r["arm"], r["i"], r["trial"], r["episode"], r["slot"], r["role"], r["task"], r["demo_task"])
                == (run["arm"], i, trial, ep, slot, role, task, demo), f"trial at {i}")
        require(when <= r["t"] <= r["decided"] <= r["released"] <= r["captured"], "window clock")
        if not slot or (not test and slot == 6):
            events.event("restore", [trial, slot, task], when, r["t"])
            events.event("handover", [trial, slot, role], events.last+550000, r["t"])
        require(r["executed"] == echo and r["external"] == shown and
                r["sent"] == (r["net"]["keys"] if role == "own" else []), "gate or feedback")
        core, ever = check_net(r, run["tick"]+32*local, core, ever, fixed)
        keys = shown or r["sent"]
        if keys:
            events.tap(keys, r["decided"], r["released"], "demo" if shown else "neuronal")
        require(r["captured"]-r["released"] >= (480000 if keys == ["ret"] else 200000), "observation delay")
        echo, when = r["sent"], r["captured"]
    require((echo, core, ever) == (end["last_action"], end["core"], end["ever"]) and
            ((start["weights"] == end["weights"]) == fixed), "end state or weight update")
    return info["finished"], max(peak, info["peak"])


def pair(folder, left, right, word):
    require(len(left) == len(right) == 17 and left[0]["role"] == right[0]["role"] == "preview", "preview")
    first = history.first_difference(left[1:], right[1:], "sent")
    count = 17 if first is None else first+2
    outside, inside = [], []
    for a, b in zip(left[:count], right[:count], strict=True):
        require(a["executed"] == b["executed"], "changed earlier motor history")
        x, y = (np.frombuffer(k.pixels(folder, r["sensor"]), np.uint8) for r in (a, b))
        diff = (x != y).reshape(800, 1280, 3).any(axis=2)
        outside.append(int(np.count_nonzero(diff & ~word)))
        inside.append(int(np.count_nonzero(diff & word)))
    return dict(first_choice=first, tasks=[left[0]["task"], right[0]["task"]],
                common_input_slots=count-1, sensor_inside_word=inside, sensor_outside_word=outside)


def report(folder, rows, refs, masks):
    test = folder.name == "tests"
    size = 17 if test else 16
    groups = [rows[i:i+size] for i in range(0, len(rows), size)]
    free = [g[1 if test else 6:] for g in groups]
    trials = []
    for g, own in zip(groups, free, strict=True):
        score = history.submitted(own, k.score(own, folder, refs))
        score["demo_task"] = g[0]["demo_task"]
        score["candidate_lines"] = [s["i"] for s in score["submissions"]
                                    if s["typed_line"].strip() == ("ls", "pwd")[score["task"] % 2]]
        trials.append(score)
    out = dict(trials=trials, all_windows=stats(rows), own=stats([r for g in free for r in g]),
               **{field: sum(t[field] for t in trials) for field in
                  ("primary", "exact", "wrong_command", "first", "pauses", "backspaces", "enters")})
    if test:
        out["pairs"] = [pair(folder, groups[i], groups[i+1], masks[groups[i][0]["task"]]) for i in (0, 2)]
    else:
        half = len(free)//2
        out["halves"] = [stats([r for g in free[i:i+half] for r in g]) for i in (0, half)]
    return out


def audit(root, phase, quick):
    folder, source = root/phase, Path(__file__).parent
    study, meta = prep.verify(root), read(folder/"meta.json")
    test = phase == "tests"
    iso, bands, masks, camera_setup = prep.setup(root)
    require(meta.get("completed") and (meta["protocol"], meta["role"], meta["iso"]) == ("H128", phase, iso)
            and sorted(meta["devices"]) == k.DEVICES and meta["setup"] == study["setup"] and
            meta["study"] == journal.fingerprint(root/"study.json"), "provenance")
    require(meta["sources"] == {p: journal.fingerprint(source/p) for p in ("binding_study.py", "route_study.py",
                                 "exposure.py", "hundred.py", "terminal_study.py")}
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                                   ("guest.mp4", "journal.jsonl", "clock.jsonl", "actions.jsonl")}, "sources")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == (612 if test else 1024), "number of windows")
    start = study["parent"]
    record = ref.state(root, "start.nvm", start["sha256"], "shift", 8240, start["last_action"])
    require(record == start, "initial state")
    states = {"start.nvm": record}
    if test:
        prior = read(root/"train/audit-quick.json")
        require(prior["manifest_sha256"] == journal.fingerprint(root/"train/meta.json"), "training archive")
        states.update(prior["endpoints"])
        refs = [set(line) for line in prior["demo_line_hashes"]]
    else:
        refs = k.demos(folder, [dict(r, task=r["demo_task"]) for r in rows if r["role"] == "observe"])
    events = k.Events(folder, meta["clock"])
    arms = TEST if test else TRAIN
    last, peak = meta["clock"], 0
    endpoints, currents = {}, {}
    parts, count = (4, 17) if test else (2, 128)
    require(len(meta["runs"]) == len(arms)*parts, "run count")
    for j, run in enumerate(meta["runs"]):
        arm, part = arms[j//parts], j % parts
        held = test or arm in ("fixed", "fixed_cross")
        binary = "fast/hold" if held else "fast/balanced"
        old = "start.nvm"
        if test and arm != "start":
            base, stage = divmod(j//4-1, 2)
            old = f"train/states/{TRAIN[base]}-{stage}.nvm"
        if not test and part == 1:
            old = f"train/states/{arm}-0.nvm"
        save = f"{phase}/states/{arm}-{part}.nvm"
        start = states[old]
        require((run["first"], run["arm"], run["part"], run["binary"], run["count"], run["old"],
                 run["before"], run["save"], run["tick"], run["previous"]) ==
                (j*count, arm, part, binary, count, old, start["sha256"], save, start["tick"], start["last_action"]),
                f"branch {j}")
        end = ref.state(root, save, run["after"], "shift", run["tick"]+32*count, run["pending"])
        batch = rows[j*count:(j+1)*count]
        last, peak = verify_run(folder, run, start, end, batch, events, last, peak)
        currents[save] = trace(root, run, start, end, batch, held)
        states[save] = endpoints[save] = end
    events.finish()
    require(set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "unattached state")
    screens = k.images(folder, rows, bands)
    require(screens["matching_task_band"] == len(rows), "document not visible throughout")
    camera = k.camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"], (r["decided"] for r in rows))
    groups = {arm: report(folder, [r for r in rows if r["arm"] == arm], refs, masks) for arm in arms}
    out = dict(protocol="H128", currents=currents, role=phase, manifest_sha256=journal.fingerprint(folder/"meta.json"),
               endpoints=endpoints, peak_acquisition=peak, camera=camera, setup_camera=camera_setup, screens=screens,
               arms=groups, demo_line_hashes=[sorted(v) for v in refs], windows=len(rows),
               trials=len(rows)//(17 if test else 16), primary=sum(v["primary"] for v in groups.values()), replayed=False)
    print("verified", phase, len(rows), out["primary"], "/", out["trials"], flush=True)
    if not quick:
        out["peak"] = k.replay(root, phase, study, meta, rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"), out)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("phase", choices=("train", "tests"))
    cli.add_argument("--quick", action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(), args.phase, args.quick)
