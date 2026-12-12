"""H120. Verify physical control and checkpoint continuity on a sealed archive.

Read only trusted local recordings. No interaction with the lab. Pair indices
refer to the first free decision as zero, excluding the preview.
"""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import struct

import numpy as np

from observatory import journal, instruction
from .pool_audit import stats
from . import route_desk
from .audit import require
from . import hundred, long_audit as history, route_build as build, terminal_audit as k
from .terminal_audit import N, read

TRAIN = ("random", "shift", "strong", "frozen")
TEST = ("random0", "shift0", "strong0", *TRAIN)


def setup(root):
    iso, bands, prior_word, _ = history.setup(root.parent/"H108")
    blank = read(root.parent/"H105/setup/meta.json")["entries"][0]["before"]
    folder = root/"setup"
    meta = read(folder/"meta.json")
    require((meta["protocol"], meta["role"], meta["iso"], sorted(meta["devices"])) ==
            ("H120", "setup", iso, k.DEVICES) and meta["completed"] and
            meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                               ("actions.jsonl", "clock.jsonl", "guest.mp4")}, "new task archive")
    events = k.Events(folder, meta["clock"])
    last = meta["clock"]
    for i, (entry, goal) in enumerate(zip(meta["entries"], route_desk.TASKS[8:], strict=True), 8):
        start, end = entry["start"], entry["end"]
        require((entry["index"], entry["task"], entry["name"], entry["before"]) ==
                (i, goal, f"terminalH120x{i}", blank) and last <= start < end <= entry["stored"], "new assignment")
        events.event("blank", [i], last, start)
        for _ in range(2):
            events.tap(["alt", "tab"], last, start)
        for keys in (["alt", "tab"], *instruction.keypresses(goal), ["ctrl", "s"], ["alt", "tab"]):
            events.tap(keys, start, end)
        events.event("store", [entry["name"]], end, entry["stored"])
        last = entry["stored"]
        before, image = (k.pixels(folder, entry[name]) for name in ("before", "image"))
        require(before[:k.BAND.start] == image[:k.BAND.start] and before[k.BAND.stop:] == image[k.BAND.stop:],
                "new task outside document band")
        bands.append(image[k.BAND])
    events.finish()
    require(len(set(bands)) == 10, "assignment collision")
    # Shift the existing per-pixel mask by the length of the changed prefix.
    # Independent check that the very same glyphs differ in the two new images.
    mask = np.zeros((800, 1280), dtype=bool)
    a, b = (np.frombuffer(band, np.uint8) for band in bands[8:])
    mask[80:135] = (a != b).reshape(55, 1280, 3).any(axis=2)
    dx = int(np.where(mask)[1].min()) - int(np.where(prior_word)[1].min())
    require(-100 < dx < 0 and np.array_equal(mask, np.roll(prior_word, dx, axis=1)), "changed word mask")
    # "stored" is the control socket acknowledgement after a stopped
    # guest snapshot. Require a real capture after the last visible action
    # and coverage of the acknowledgement by the final 10 Hz frame.
    camera = k.camera(folder, meta["clock"], meta["entries"][0]["start"], meta["entries"][-1]["end"])
    final = history.h.lines(folder/"clock.jsonl")[-1]
    require(last < meta["clock"]+camera["frames"]*100_000 and
            last < final["captured"]+100_000, "snapshot outside last video frame")
    camera["ack_after_last_capture_us"] = last-final["captured"]
    return iso, bands, {6: prior_word, 8: mask}, camera


def compare_pair(folder, left, right, word):
    choice = history.first_difference(left, right, "sent")
    sensor = history.first_difference(left, right, "sensor")
    require(choice is None or sensor is not None and sensor <= choice, "choice before sensory difference")
    limit = 8 if choice is None else choice+1
    out = dict(tasks=[left[0]["task"], right[0]["task"]], first_choice=choice, first_sensor=sensor,
               common_input_slots=limit, different_slots=sum(x["sent"] != y["sent"] for x, y in zip(left, right)),
               same_taps=[k for r in left for k in r["sent"]] == [k for r in right for k in r["sent"]])
    for i in range(limit):
        require(left[i]["executed"] == right[i]["executed"], "early echo divergence")
    for field in ("image", "sensor"):
        outside, inside = [], []
        for i in range(limit):
            a, b = (np.frombuffer(k.pixels(folder, r[field]), np.uint8) for r in (left[i], right[i]))
            diff = (a != b).reshape(800, 1280, 3).any(axis=2)
            inside.append(int(np.count_nonzero(diff & word)))
            outside.append(int(np.count_nonzero(diff & ~word)))
        out[field+"_outside_word"] = outside
        out[field+"_inside_word"] = inside
    return out


def state(root, path, digest, profile, tick, pending):
    file = root/path
    with file.open("rb") as stream:
        magic, size = struct.unpack("<8sI", stream.read(12))
        require(magic.decode() == build.MAGIC[profile] and size <= 32*2**20 and
                file.stat().st_size == 20+size+44*N and journal.fingerprint(file) == digest, "state integrity")
        stream.seek(12+size)
        cells = np.frombuffer(stream.read(44*N), dtype="<u4").reshape(N, 11)
    core = [int(np.count_nonzero(c[:, 4] == tick)) for c in np.split(cells, 8)]
    return dict(sha256=digest, tick=tick, last_action=pending, core=core,
                ever=int(np.count_nonzero(cells[:, 5])), weights=sha256(cells[:, 6:10].tobytes()).hexdigest())


def check_net(row, tick, previous, ever, fixed, *, shape=(1_012_346, 52_014_848), relay=False):
    net = row["net"]
    require((net["neurons"], net["synapses"], net["start"], net["end"], len(net["bins"])) ==
            (*shape, tick*10000+1, (tick+32)*10000, 32), "dimensions")
    hits, first, arrivals = [0]*29, [32]*29, [0]*29
    for j, b in enumerate(net["bins"]):
        matrix = b["traffic"]
        require(b["copy"] == [j == 0 and row["executed"] == [p] for p in k.PORTS] and
                len(matrix) == 64 and min(matrix) >= 0 and
                [sum(matrix[i:i+8]) for i in range(0, 64, 8)] == [4*x for x in previous], "copy or traffic")
        previous = b["core"]
        require(len(previous) == 8 and min(previous) >= 0 and max(previous) <= N//8 and
                ever <= b["ever"] <= N and sum(previous) <= b["integrated"] <= N and
                len(b["motor"]) == len(b["motor_arrivals"]) == 29 and
                sum(b["motor_arrivals"]) <= sum(previous), "core or motor counts")
        ever = b["ever"]
        require(min(b["increase"], b["decrease"], b["movement"]) >= 0 and
                (not fixed or b["increase"] == b["decrease"] == b["movement"] == 0), "plasticity")
        require(len(b["planes"]) == len(b["fan"]) == 3 and sum(b["planes"]) == b["visual"] and
                sum(b["fan"]) == b["visual_arrivals"] and b["visual_arrivals"] <= N*480, "delivery")
        for i, (hit, amount) in enumerate(zip(b["motor"], b["motor_arrivals"], strict=True)):
            extra = b["relay"][i] if relay else 0
            require(hit in (0, 1) and 0 <= amount <= 256 and hit <= amount+extra, "terminal motor")
            arrivals[i] += amount
            if hit:
                hits[i] += 1
                first[i] = min(first[i], j)
    rank = [(n, -t, a) for n, t, a in zip(hits, first, arrivals)]
    top = max(rank)
    keys = [k.PORTS[rank.index(top)]] if top[0] and rank.count(top) == 1 else []
    require(net["motor"] == hits and net["keys"] == keys, "external decoder")
    return previous, ever


def validate_run(root, folder, run, start, end, rows, events, last, peak):
    test = folder.name == "tests"
    info, guard = run["info"], run["budget"]
    require(guard["previous_peak"] == peak and guard["raw_bytes"] == 46*N and
            guard["reserve"] == max(46*N+hundred.GIB, peak+256*2**20) and
            guard["available"] >= guard["reserve"]+6*hundred.GIB and guard["disk"] >= 88*N+4*hundred.GIB and
            0 < info["peak"] < guard["reserve"] and info["bytes"] == (root/run["save"]).stat().st_size,
            "resources")
    require(info["header"] == dict(n=N, tick=start["tick"], seed=71) and last <= info["start"] <= info["ready"]
            and rows[-1]["captured"] <= info["saving"] <= info["finished"], "model clock")
    fixed = run["binary"].endswith("/hold")
    echo, core, ever, when = start["last_action"], start["core"], start["ever"], info["ready"]
    for local, r in enumerate(rows):
        i = run["first"]+local
        trial, slot = divmod(i, 9 if test else 16)
        ep = trial % (6 if test else 8)
        task = (6, 7, 8, 9, 8, 9)[ep] if test else (0, 1, 1, 0)[ep % 4]
        role = ("preview" if slot == 0 else "own") if test else ("observe" if slot < 6 else "own")
        shown = k.COMMANDS[task][slot:slot+1] if role == "observe" else []
        require((r["arm"], r["i"], r["trial"], r["episode"], r["slot"], r["role"], r["task"]) ==
                (run["arm"], i, trial, ep, slot, role, task), f"trial at {i}")
        require(when <= r["t"] <= r["decided"] <= r["released"] <= r["captured"], "window clock")
        if not slot or (test and ep >= 4 and slot == 1) or (not test and slot == 6):
            target = -1 if test and ep >= 4 and slot == 0 else task
            events.event("restore", [trial, slot, target], when, r["t"])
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
            (not fixed or start["weights"] == end["weights"]), "end state")
    return info["finished"], max(peak, info["peak"])


def population(folder, rows, refs, mask):
    test = folder.name == "tests"
    size = 9 if test else 16
    groups = [rows[i:i+size] for i in range(0, len(rows), size)]
    own = [g[1 if test else 6:] for g in groups]
    trials = [history.submitted(g, k.score(g, folder, refs)) for g in own]
    result = dict(trials=trials, all_windows=stats(rows), own=stats([r for g in own for r in g]),
                  **{field: sum(t[field] for t in trials) for field in
                     ("primary", "exact", "wrong_command", "first", "pauses", "backspaces", "enters")})
    if test:
        result["pairs"] = []
        for i in (0, 2, 4):
            left, right = own[i:i+2]
            # An equal preview need not have contained the task.
            pair = compare_pair(folder, left, right, mask[left[0]["task"]])
            pair.update(preview_equal=groups[i][0]["sensor"] == groups[i+1][0]["sensor"],
                        first_planes=[stats(g[:1])["planes"] for g in (left, right)])
            result["pairs"].append(pair)
    return result


def audit(root, phase, quick):
    folder, source = root/phase, Path(__file__).parent
    study, meta = read(root/"study.json"), read(folder/"meta.json")
    test = phase == "tests"
    iso, bands, mask, _ = setup(root)
    setups = [root.parent/k/"setup/meta.json" for k in ("H105", "H108")] + [root/"setup/meta.json"]
    bands.append(k.pixels(setups[0].parent, read(setups[0])["entries"][0]["before"])[k.BAND])
    require(len(set(bands)) == 11, "no distinct blank preview")
    require(meta.get("completed") and (meta["protocol"], meta["role"], meta["iso"]) == ("H120", phase, iso)
            and sorted(meta["devices"]) == k.DEVICES and meta["setup"] == [journal.fingerprint(p) for p in setups]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and study["parent"] == journal.fingerprint(root.parent/"H108/start.nvm")
            and study["profiles"] == {k: list(v) for k, v in build.PROFILES.items()}
            and study["panels"] == build.PINS and study["reference"] == journal.fingerprint(root.parent/"H114/study.json") and
            study["magic"] == build.MAGIC and study["plan"] == journal.fingerprint(source/"H120.md")
            and study["builder"] == journal.fingerprint(source/"route_build.py"), "provenance")
    require(meta["sources"] == {p: journal.fingerprint(source/p) for p in ("route_study.py", "H120.md",
                                "route_build.py", "exposure.py", "hundred.py", "route_desk.py", "terminal_study.py")}
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                                   ("guest.mp4", "journal.jsonl", "clock.jsonl", "actions.jsonl")}, "sources")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == (378 if test else 512), "wrong number of windows")
    states = {}
    for p in build.PROFILES:
        require(study["records"][p]["sources"] == build.hashes(build.generate(root, p)), "source identity")
        for name in ("balanced", "hold", "start.nvm"):
            path = p+"/"+name
            require(study["artifacts"][path] == journal.fingerprint(root/path), "artifact identity")
        states[path] = state(root, path, study["artifacts"][path], p, 48, [])
    require(len({states[p]["weights"] for p in states}) == 1, "unequal start weights")
    if test:
        parent = read(root/"train/audit-quick.json")
        require(parent["manifest_sha256"] == journal.fingerprint(root/"train/meta.json"), "training archive")
        states.update(parent["endpoints"])
        refs = [set(line) for line in parent["demo_line_hashes"]]
    else:
        refs = k.demos(folder, rows)
    events = k.Events(folder, meta["clock"])
    arms = TEST if test else TRAIN
    last, peak = meta["clock"], 0
    endpoints = {}
    parts, count = (6, 9) if test else (2, 64)
    require(len(meta["runs"]) == len(arms)*parts, "run count")
    for j, run in enumerate(meta["runs"]):
        arm, part = arms[j//parts], j % parts
        profile = "shift" if arm == "frozen" else arm.removesuffix("0")
        binary = profile+("/hold" if test or arm == "frozen" else "/balanced")
        old = profile+"/start.nvm" if (arm.endswith("0") or not test and part == 0) else (
            f"train/states/{arm}-{1 if test else 0}.nvm")
        save = f"{phase}/states/{arm}-{part}.nvm"
        start = states[old]
        require((run["first"], run["arm"], run["part"], run["binary"], run["count"], run["old"],
                 run["before"], run["save"], run["tick"], run["previous"]) ==
                (j*count, arm, part, binary, count, old, start["sha256"], save, start["tick"], start["last_action"]),
                f"branch {j}")
        end = state(root, save, run["after"], profile, run["tick"]+32*count, run["pending"])
        last, peak = validate_run(root, folder, run, start, end, rows[j*count:(j+1)*count], events, last, peak)
        states[save] = endpoints[save] = end
    events.finish()
    require(set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "unattached state")
    views = [dict(r, task=10) if test and r["episode"] >= 4 and r["slot"] == 0 else r for r in rows]
    screens = k.images(folder, views, bands)
    require(screens["matching_task_band"] == len(rows), "document not visible throughout")
    camera = k.camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"], (r["decided"] for r in rows))
    groups = {arm: population(folder, [r for r in rows if r["arm"] == arm], refs, mask) for arm in arms}
    out = dict(protocol="H120", role=phase, manifest_sha256=journal.fingerprint(folder/"meta.json"),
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
