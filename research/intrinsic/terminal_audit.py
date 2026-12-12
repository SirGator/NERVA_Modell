"""H105 offline audit. --quick never starts the model. Only trusted private study artifacts."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from math import perm, prod
import json
import os
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from observatory import instruction, journal
from . import hundred, hundred_audit as h, terminal_build as build, terminal_desk as desk
from .audit import require


N, SEED, TICKS = 1_000_000, 71, 32
PORTS = ("a", "d", "b", "c", *"efghijklmnopqrstuvwxyz", "spc", "backspace", "ret")
TRAIN = ("free", "watch", "fixed")
TESTS = ("base", *TRAIN)
TRAIN_TASKS = (0, 1, 1, 0) * 3
COMMANDS = (["l", "s", "ret"], ["p", "w", "d", "ret"])
DEVICES = ["compat_monitor0", "compat_monitor1", "parallel0", "serial0"]
ATTENUATE = bytes(i//5 for i in range(256))
PARENT = "32af5d07087225a02d28c7415ec9f748a9b576bf83316cd3d6189fd4491c4fdb"


def read(path):
    return json.loads(path.read_text())


def manifest(folder, role):
    meta = read(folder/"meta.json")
    files = {"guest.mp4", "clock.jsonl", "actions.jsonl"}
    if role != "setup":
        files.add("journal.jsonl")
    require(meta["protocol"] == "H105" and meta["role"] == role and meta["completed"]
            and sorted(meta["devices"]) == DEVICES, f"{role} identity or guest channels")
    require(meta["hashes"] == {f: journal.fingerprint(folder/f) for f in files}, f"{role} hashes")
    return meta


def camera(folder, start, first, last, decisions=()):
    clock = h.lines(folder/"clock.jsonl")
    count = repeated = 0
    previous = start-1
    pending = iter(decisions)
    decision = next(pending, float("inf"))
    for c in clock:
        t = c["captured"]
        index = max(count, (t-start)*10//1_000_000) if count else 0
        require(c["start"] == start and c["fps"] == 10 and t > previous and
                c["frame"] == index and c["repeated"] == index-count, "camera clock")
        if t >= decision:
            decision = next(pending, float("inf"))
            require(t < decision, "no intervening camera frame")
        repeated += index-count
        previous, count = t, index+1
    require(clock and clock[0]["captured"] <= first and previous >= last and
            decision == float("inf"), "camera coverage")
    media = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-count_packets", "-show_entries",
        "stream=codec_type,width,height,avg_frame_rate,nb_read_packets", "-of", "json",
        str(folder/"guest.mp4")]))
    stream, = media["streams"]
    require((stream["codec_type"], stream["width"], stream["height"], stream["avg_frame_rate"],
             int(stream["nb_read_packets"])) == ("video", 1280, 800, "10/1", count), "camera stream")
    return dict(frames=count, repeated=repeated, seconds=count/10)


class Events:
    def __init__(self, folder, start):
        self.rows = iter(h.lines(folder/"actions.jsonl"))
        self.last = start

    def event(self, tag, values, start, end, origin="extern"):
        e = next(self.rows, None)
        require(e and (e["origin"], e["type"], e["values"]) == (origin, tag, values) and
                max(start, self.last) <= e["t"] <= end, f"expected {origin} {tag} {values} after {self.last}")
        self.last = e["t"]

    def tap(self, keys, start, end, origin="extern"):
        self.event("keys", keys, start, end, origin)
        down = self.last
        self.event("keys", [], start, end, origin)
        require(self.last-down >= (45_000 if origin == "neuronal" else 55_000), "tap duration")

    def finish(self):
        require(next(self.rows, None) is None, "additional control event")


def pixels(folder, key):
    require(re.fullmatch("[a-f0-9]{64}", key), "frame identity")
    with Image.open(folder/"frames"/f"{key}.png") as im:
        require(im.mode == "RGB" and im.size == (1280, 800) and im.format == "PNG", "screen geometry")
        rgb = im.tobytes()
    require(sha256(b"1280,800:"+rgb).hexdigest() == key, "changed frame")
    return rgb


# All six sentences on the saved desktop lie inside this band. Never used
# for model input. The full 1280x800 sensor frame is verified separately.
BAND = slice(80*1280*3, 135*1280*3)


def setup(root):
    folder = root/"setup"
    meta = manifest(folder, "setup")
    events = Events(folder, meta["clock"])
    bands = []
    last = meta["clock"]
    for i, (entry, text) in enumerate(zip(meta["entries"], desk.TASKS, strict=True)):
        start, end = entry["start"], entry["end"]
        require((entry["index"], entry["task"], entry["name"]) == (i, text, f"terminalH105x{i}")
                and last <= start < end <= entry["stored"], "setup order or task")
        events.event("blank", [i], last, start)
        for _ in range(2):
            events.tap(["alt", "tab"], last, start)
        for keys in (["alt", "tab"], *instruction.keypresses(text), ["ctrl", "s"], ["alt", "tab"]):
            events.tap(keys, start, end)
        events.event("store", [entry["name"]], end, entry["stored"])
        last = entry["stored"]
        before = pixels(folder, entry["before"])
        image = pixels(folder, entry["image"])
        require(before[:BAND.start] == image[:BAND.start] and before[BAND.stop:] == image[BAND.stop:]
                and image[BAND] != before[BAND], "setup difference outside task")
        bands.append(image[BAND])
    events.finish()
    require(len(set(bands)) == 6 and len({e["before"] for e in meta["entries"]}) == 1, "setup references")
    return meta, bands, camera(folder, meta["clock"], meta["entries"][0]["start"], last)


def terminal_line(folder, key):
    # The first returned line under the command on this saved Xfce terminal.
    # Comparing it excludes both the assignment and the echoed command.
    rgb = np.frombuffer(pixels(folder, key), np.uint8).reshape(800, 1280, 3)
    return sha256(rgb[284:300, 230:1032].tobytes()).hexdigest()


def images(folder, rows, bands):
    seen = set()
    mapping, text = {}, {}
    same = changes = 0
    for r in rows:
        key, sensor, after = r["image"], r["sensor"], r["after"]
        if key not in mapping:
            raw = pixels(folder, key)
            require(pixels(folder, sensor) == raw.translate(ATTENUATE), f"sensor at {r['i']}")
            mapping[key] = sensor
            text[key] = bands.index(raw[BAND]) if raw[BAND] in bands else None
            seen.update((key, sensor))
        require(sensor == mapping[key], "non-deterministic sensor")
        if after not in seen:
            pixels(folder, after)
            seen.add(after)
        matched = text[key] == r["task"]
        if r["slot"] == 0 or folder.name == "train" and r["slot"] == 6:
            require(matched, f"restored assignment at {r['i']}")
        same += matched
        changes += key != after
    require({p.name for p in (folder/"frames").iterdir()} == {k+".png" for k in seen},
            "unaccounted image")
    return dict(files=len(seen), inputs=len(mapping), matching_task_band=same, changed_after=changes)


def checkpoint(path, tick, *, legacy=False):
    """Read-only check of the cell payload and its endpoint counters."""
    with path.open("rb") as stream:
        magic, size = struct.unpack("<8sI", stream.read(12))
        require(magic == (b"NV103A01" if legacy else b"NV105K01") and size <= 16*2**20 and
                path.stat().st_size == 20+size+44*N, "checkpoint geometry")
        head = json.loads(stream.read(size))
    ports = 2 if legacy else 29
    require((head["n"], head["seed"], head["tick"], len(head["sensory"]), len(head["motor"]),
             len(head["copies"])) == (N, SEED, tick, 256, ports, ports), "checkpoint header")
    words = np.memmap(path, dtype="<u4", mode="r", offset=12+size, shape=(N, 11))
    core = (words[:, 4] == tick).reshape(8, N//8).sum(axis=1).tolist()
    ever = int(np.count_nonzero(words[:, 5]))
    weights = sha256(words[:, 6:10].tobytes()).hexdigest()
    return head, words, dict(core=core, ever=ever, weights=weights)


def provenance(root):
    archive = root.parent/"H103"
    folder = archive/"H100"
    old = folder/"states/2-1.nvm"
    parent = read(archive/"study.json")
    prior = read(folder/"meta.json")
    study = read(root/"study.json")
    require(journal.fingerprint(old) == PARENT == read(folder/"audit.json")["states"][old.name]
            == study["parent"] and prior["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl")
            and parent["study"] == "H103" and journal.fingerprint(archive/"affine") ==
            parent["binary"] == prior["binary"], "H103 provenance")
    require(study["study"] == "H105" and study["magic"] == "NV105K01" and
            study["builder"] == journal.fingerprint(Path(build.__file__)) and
            study["sources"] == {k: sha256(v.encode()).hexdigest() for k, v in build.generate(parent).items()}
            and study["artifacts"] == {k: journal.fingerprint(root/k) for k in ("keys", "fixed", "start.nvm")},
            "H105 build or artifacts")
    original, old_words, _ = checkpoint(old, 48, legacy=True)
    head, words, state = checkpoint(root/"start.nvm", 48)
    require(np.array_equal(old_words, words) and
            dict(head, motor=head["motor"][:2], copies=head["copies"][:2]) == original, "migration")
    rows = [r for r in h.lines(folder/"journal.jsonl") if r["trial"] == 2]
    last = rows[-1]
    require(len(rows) == 12 and last["cells"] == N and last["seed"] == SEED and last["cycle"] == "a"
            and last["sent"] == last["net"]["keys"] and last["net"]["end"] == 480000 and
            all(state[k] == last["net"]["bins"][-1][k] for k in ("core", "ever")), "parent history")
    return study, state, last["sent"]


def neural(row, tick, prev, ever, frozen, n=N):
    net = row["net"]
    bins = net["bins"]
    require(len(bins) == TICKS and net["neurons"] == n+256+58 and
            net["synapses"] == 5*n+29*(256+128) and net["start"] == tick*10000+1 and
            net["end"] == (tick+TICKS)*10000, f"network or clock at {row['i']}")
    hits, first, totals = [0]*29, [TICKS]*29, [0]*29
    for j, b in enumerate(bins):
        loc = f"{row['i']}/{j}"
        require(b["copy"] == [j == 0 and row["executed"] == [k] for k in PORTS], f"feedback {loc}")
        traffic = b["traffic"]
        require(len(traffic) == 64 and min(traffic) >= 0 and
                [sum(traffic[i:i+8]) for i in range(0, 64, 8)] == [4*x for x in prev],
                f"recurrent traffic {loc}")
        prev = b["core"]
        require(len(prev) == 8 and min(prev) >= 0 and max(prev) <= n//8 and
                ever <= b["ever"] <= n and sum(prev) <= b["integrated"] <= n and b["us"] >= 0,
                f"core counts {loc}")
        ever = b["ever"]
        require(b["increase"] >= 0 and b["decrease"] >= 0 and b["movement"] >= 0 and
                (not frozen or b["increase"] == b["decrease"] == b["movement"] == 0),
                f"plasticity {loc}")
        require(len(b["motor"]) == len(b["motor_arrivals"]) == 29 and
                sum(b["motor_arrivals"]) <= sum(prev), f"port counts {loc}")
        for k, (fired, count) in enumerate(zip(b["motor"], b["motor_arrivals"], strict=True)):
            require(fired in (0, 1) and fired <= count <= 256, f"impulses {loc}")
            totals[k] += count
            if fired:
                hits[k] += 1
                first[k] = min(first[k], j)
    # Independent decoder. Rank by spikes, then earliest impulse, then
    # arrivals. No preference for an earlier position in the port array.
    rank = [(count, -t, total) for count, t, total in zip(hits, first, totals)]
    best = max(rank)
    choice = [PORTS[rank.index(best)]] if best[0] and rank.count(best) == 1 else []
    require(net["motor"] == hits and net["keys"] == choice, f"motor rank at {row['i']}")
    return prev, ever


def state_name(phase, arm, part):
    return f"{phase}/states/{arm}-{part}.nvm"


def schedule(phase):
    train = phase == "train"
    arms, parts, count = (TRAIN, 2, 96) if train else (TESTS, 4, 8)
    for index, arm in enumerate(arms):
        for part in range(parts):
            base = (train and part == 0) or arm == "base"
            old = "start.nvm" if base else state_name("train", arm, 0 if train else 1)
            tick = 48 if base else 48+TICKS*(96 if train else 192)
            yield dict(arm=arm, part=part, first=(index*parts+part)*count, count=count,
                       tick=tick, old=old, save=state_name(phase, arm, part),
                       binary="keys" if train and arm != "fixed" else "fixed")


def check_run(root, run, wanted, rows, states, events, previous_time, peak):
    require(all(run[k] == v for k, v in wanted.items()), f"wrong fork {wanted['save']}")
    arm, phase = run["arm"], run["save"].split("/")[0]
    train = phase == "train"
    info = run["info"]
    guard = run["budget"]
    require(guard["previous_peak"] == peak and guard["raw_bytes"] == 46*N and
            guard["reserve"] == max(46*N+hundred.GIB, peak+256*2**20) and
            guard["available"] >= guard["reserve"] + 6*hundred.GIB and
            guard["disk"] >= 88*N + 4*hundred.GIB and info["peak"] < guard["reserve"], "budget")
    start, previous, before = states[run["old"]]
    require(run["previous"] == previous and run["before"] == before and
            run["after"] == journal.fingerprint(root/run["save"]), f"state chain {run['save']}")
    require(info["header"] == dict(n=N, seed=SEED, tick=run["tick"]) and
            previous_time <= info["start"] <= info["ready"] <= rows[0]["t"] and
            rows[-1]["captured"] <= info["saving"] <= info["finished"] and
            (root/run["save"]).stat().st_size == info["bytes"] and 0 < info["peak"] < 7*hundred.GIB,
            f"process {run['save']}")
    prev, ever, t = start["core"], start["ever"], info["ready"]
    for local, r in enumerate(rows):
        i = run["first"]+local
        trial, slot = divmod(i, 16 if train else 8)
        episode = trial % (12 if train else 4)
        task = TRAIN_TASKS[episode] if train else 2+episode
        observe = train and arm != "free" and slot < 6
        role = "observe" if observe else "own"
        external = COMMANDS[task][slot:slot+1] if observe else []
        require((r["i"], r["arm"], r["trial"], r["episode"], r["slot"], r["task"], r["role"]) ==
                (i, arm, trial, episode, slot, task, role), f"assignment/role at {i}")
        require(t <= r["t"] <= r["decided"] <= r["released"] <= r["captured"], f"clock at {i}")
        if slot == 0 or train and slot == 6:
            events.event("restore", [trial, slot, task], t, r["t"])
            events.event("handover", [trial, slot, role], events.last+550_000, r["t"])
        require(r["executed"] == previous and r["external"] == external and
                r["sent"] == ([] if observe else r["net"]["keys"]), f"feedback or demonstration at {i}")
        prev, ever = neural(r, run["tick"]+local*TICKS, prev, ever, run["binary"] == "fixed")
        if external or r["sent"]:
            events.tap(external or r["sent"], r["decided"], r["released"], "demo" if observe else "neuronal")
        wait = 480_000 if (external or r["sent"]) == ["ret"] else 200_000
        require(r["captured"]-r["released"] >= wait, f"post-action observation at {i}")
        previous, t = r["sent"], r["captured"]
    _, _, state = checkpoint(root/run["save"], run["tick"]+len(rows)*TICKS)
    require(run["pending"] == previous and (state["core"], state["ever"]) == (prev, ever) and
            (run["binary"] != "fixed" or state["weights"] == start["weights"]), "endpoint counters or weights")
    states[run["save"]] = state, previous, run["after"]
    return info["finished"]


def permutation(taps, goal):
    """One uniformly random bijection on 29 names for a whole fixed trace."""
    if len(taps) != len(goal) or len(set(taps)) != len(goal):
        return Fraction(0)
    return Fraction(1, perm(len(PORTS), len(goal)))


def demos(folder, rows):
    # Every shot is linked to a checked physical demonstration. An output
    # match is a pixel control only. Keep individual frames for inspection.
    refs = [set(), set()]
    for r in rows:
        if r["external"] == ["ret"]:
            refs[r["task"]].add(terminal_line(folder, r["after"]))
    require(all(refs) and refs[0].isdisjoint(refs[1]), "ambiguous demonstration images")
    return refs


def score(rows, folder, refs):
    task = rows[0]["task"]
    goal = COMMANDS[task % 2]
    taps = [key for r in rows for key in r["sent"]]
    length = next((i for i, (a, b) in enumerate(zip(goal, taps)) if a != b), min(len(taps), len(goal)))
    submitted = [dict(i=r["i"], after=r["after"],
                      matches_line=terminal_line(folder, r["after"]) in refs[task % 2])
                 for r in rows if r["sent"] == ["ret"]]
    return dict(task=task, trial=rows[0]["trial"], episode=rows[0]["episode"], target=goal,
                slots=[(r["sent"] or [None])[0] for r in rows], taps=taps, exact=taps == goal,
                primary=taps == goal and submitted[0]["matches_line"], submissions=submitted,
                permutation_exact=str(permutation(taps, goal)),
                wrong_command=taps == COMMANDS[1-task % 2], first=length > 0, prefix=length,
                extra_after_target=max(0, len(taps)-len(goal)) if length == len(goal) else 0,
                pauses=len(rows)-len(taps), enters=taps.count("ret"), backspaces=taps.count("backspace"))


def totals(rows):
    bins = [b for r in rows for b in r["net"]["bins"]]
    own = [r for r in rows if r["role"] == "own"]
    return dict(windows=len(rows), ticks=len(bins), own=len(own), observed=len(rows)-len(own),
                taps=sum(bool(r["sent"]) for r in own), pauses=sum(not r["sent"] for r in own),
                demo=sum(bool(r["external"]) for r in rows),
                suppressed=sum(r["role"] == "observe" and bool(r["net"]["keys"]) for r in rows),
                keys=dict(Counter(k for r in own for k in r["sent"])),
                motor_spikes=sum(sum(b["motor"]) for b in bins),
                motor_arrivals=sum(sum(b["motor_arrivals"]) for b in bins),
                silent_motor=sum(not any(r["net"]["motor"]) for r in rows),
                unresolved_tie=sum(bool(any(r["net"]["motor"])) and not r["net"]["keys"] for r in rows),
                core_spikes=sum(sum(b["core"]) for b in bins), ever_last_branch=bins[-1]["ever"],
                traffic=sum(sum(b["traffic"]) for b in bins),
                cross=sum(sum(b["traffic"])-sum(b["traffic"][::9]) for b in bins),
                kernel_s=sum(b["us"] for b in bins)/1e6,
                **{k: sum(b[k] for b in bins) for k in
                   ("visual", "visual_arrivals", "increase", "decrease", "movement", "integrated")})


def report(rows, folder, refs):
    train = folder.name == "train"
    size = 16 if train else 8
    groups = [rows[i:i+size] for i in range(0, len(rows), size)]
    # Only the ten post-reset own slots are comparable across training arms.
    trials = [score(g[6:] if train else g, folder, refs) for g in groups]
    probs = [Fraction(t["permutation_exact"]) for t in trials]
    result = dict(trials=trials, all_windows=totals(rows),
                  permutation_expected_exact=str(sum(probs)),
                  permutation_any_exact_independent=str(1-prod(1-p for p in probs)),
                  unique_keys=len({k for t in trials for k in t["taps"]}),
                  **{k: sum(e[k] for e in trials) for k in
                     ("primary", "exact", "wrong_command", "first", "pauses", "enters", "backspaces")})
    if train:
        result["initial_own"] = [score(g[:6], folder, refs) for g in groups] if rows[0]["arm"] == "free" else []
        result["post_reset"] = totals([r for r in rows if r["slot"] >= 6])
    else:
        pairs = []
        for j in (0, 2):
            a, b = trials[j:j+2]
            left, right = groups[j:j+2]
            def first(field):
                return next((i for i, (u, v) in enumerate(zip(left, right, strict=True))
                             if u[field] != v[field]), None)
            sensor, sent = first("sensor"), first("sent")
            require(sent is None or sensor is not None and sensor <= sent, "divergence before sensory contrast")
            both = a["primary"] and b["primary"]
            require(not both or len(a["taps"]) != len(b["taps"]), "impossible joint solution")
            pairs.append(dict(tasks=[a["task"], b["task"]], same_taps=a["taps"] == b["taps"],
                              first_sensor=sensor, first_choice=sent, both=both))
        result["pairs"] = pairs
    return result


def verify(root, phase, setup_meta, bands, states, refs=None):
    folder = root/phase
    meta = manifest(folder, phase)
    source = Path(__file__).parent
    require(meta["iso"] == setup_meta["iso"] and meta["created"] <= meta["completed"] and
            meta["setup"] == journal.fingerprint(root/"setup/meta.json") and
            meta["study"] == journal.fingerprint(root/"study.json") and
            meta["sources"] == {k: journal.fingerprint(source/k) for k in
                                ("terminal_study.py", "H105.md", "exposure.py", "hundred.py", "terminal_desk.py")},
            "guest, executable or controller changed")
    rows = h.lines(folder/"journal.jsonl")
    planned = list(schedule(phase))
    require(len(rows) == sum(r["count"] for r in planned) and
            {str(p.relative_to(root)) for p in (folder/"states").iterdir()} ==
            {r["save"] for r in planned}, "unexpected length or state set")
    events = Events(folder, meta["clock"])
    last, peak = meta["clock"], 0
    for run, wanted in zip(meta["runs"], planned, strict=True):
        i = wanted["first"]
        last = check_run(root, run, wanted, rows[i:i+wanted["count"]], states, events, last, peak)
        peak = max(peak, run["info"]["peak"])
    events.finish()
    screen = images(folder, rows, bands)
    film = camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"], (r["decided"] for r in rows))
    if phase == "train":
        refs = demos(folder, rows)
    arms = {arm: report([r for r in rows if r["arm"] == arm], folder, refs)
            for arm in (TRAIN if phase == "train" else TESTS)}
    out = dict(manifest_sha256=journal.fingerprint(folder/"meta.json"), camera=film, screens=screen, arms=arms,
               windows=len(rows), primary=sum(s["primary"] for s in arms.values()),
               trials=sum(len(s["trials"]) for s in arms.values()),
               endpoints={r["save"]: dict(sha256=r["after"], last_action=states[r["save"]][1],
                                          weights_sha256=states[r["save"]][0]["weights"]) for r in meta["runs"]})
    out.update(demo_line_hashes=[sorted(v) for v in refs], peak_acquisition=peak,
               exact=sum(s["exact"] for s in arms.values()))
    return meta, rows, out


def replay(root, phase, study, meta, rows):
    """Use only the verified RGB sensor stream and actual preceding own tap."""
    folder = root/phase
    with TemporaryDirectory(dir=root) as work:
        tmp = Path(work)
        path, dest = tmp/"input.ppm", tmp/"replayed.nvm"
        peak = 0
        for run in meta["runs"]:
            i = run["first"]
            start, binary = root/run["old"], root/run["binary"]
            require(journal.fingerprint(start) == run["before"] and
                    journal.fingerprint(binary) == study["artifacts"][run["binary"]] and
                    hundred.sizes(binary) == study["dims"], "changed model or start")
            guard = hundred.budget(folder, N, study["dims"], peak)
            print("replaying", run["save"], flush=True)
            with hundred.process(binary, N, start, dest, expected_tick=run["tick"]) as (info, query):
                for r in rows[i:i+run["count"]]:
                    journal.restore_frame(folder, r["sensor"], path)
                    net = query(path, r["executed"])
                    require(h.exact(net, r["net"]), f"model replay diverged at {r['i']}")
            require(info["peak"] < guard["reserve"] and info["bytes"] == run["info"]["bytes"]
                    and journal.fingerprint(dest) == run["after"] == journal.fingerprint(root/run["save"]),
                    f"checkpoint mismatch at {run['save']}")
            peak = max(peak, info["peak"])
            dest.unlink()
            print("replayed", run["save"], run["after"], flush=True)
    return peak


def audit(root, phase, quick=False):
    os.umask(0o077)
    study, state, previous = provenance(root)
    setup_meta, bands, film = setup(root)
    reference = read(root/"reference.json")
    require(reference["ticks"] == 96 and reference["identical_bytes"] == 44*N and
            reference["study"] == journal.fingerprint(root/"study.json") and
            reference["setup"] == journal.fingerprint(root/"setup/meta.json"), "reference binding")
    states = {"start.nvm": (state, previous, study["artifacts"]["start.nvm"])}
    refs = None
    if phase == "tests":
        # Derive all family states and previous physical taps from the complete
        # training archive. No need to wait for a separate training replay.
        refs = verify(root, "train", setup_meta, bands, states)[2]["demo_line_hashes"]
    meta, rows, out = verify(root, phase, setup_meta, bands, states, refs)
    out.update(protocol="H105", role=phase, study_sha256=reference["study"],
               setup_sha256=reference["setup"], setup_camera=film, replayed=False,
               training_sha256=journal.fingerprint(root/"train/meta.json"))
    print("verified", phase, out["windows"], "windows", out["primary"], "/", out["trials"], flush=True)
    if not quick:
        out["peak"] = replay(root, phase, study, meta, rows)
        out["replayed"] = True
    target = root/phase/("audit-quick.json" if quick else "audit.json")
    journal.store(target, out)
    print(target, flush=True)
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("phase", choices=("train", "tests"))
    cli.add_argument("--quick", action="store_true", help="skip model replay and write audit-quick.json only")
    args = cli.parse_args()
    audit(args.root.resolve(), args.phase, args.quick)
