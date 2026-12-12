"""E5. Physical motor pairs followed by visual starts with closed motor feedback."""
import argparse
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import time

from observatory import journal
from observatory.live import versions
from observatory.monitor import Resources
from observatory.rig import Device, Recorder, now, request, session, snapshot
from .audit import require
from .run import BINARY, KEYS, ROOT

SLOTS = 6
WINDOW = 50_000


def schedule(seed):
    """External presentation and scoring only. The model never sees the schedule."""
    rng = random.Random(seed)
    keys = rng.sample(KEYS, len(KEYS))
    pairs, suffixes = [], {}
    offset = 0
    for size in (2, 2, 2, 3, 3, 3, 3, 4, 4):
        path = keys[offset:offset+size]
        pairs.extend(zip(path, path[1:]))
        suffixes.update((k, path[i:]) for i, k in enumerate(path))
        offset += size
    for epoch in range(8):
        for j, pair in enumerate(rng.sample(pairs, len(pairs))):
            for slot, letter in enumerate(pair):
                yield "practice", epoch*len(pairs)+j, slot, letter
    for phase in ("shift", "zoom"):
        for trial, prompt in enumerate(rng.sample(KEYS, len(KEYS))):
            target = suffixes[prompt]
            for slot in range(SLOTS):
                yield phase, trial, slot, target[slot] if slot < len(target) else None


@contextmanager
def pulses(binary, initial_path, *, save=None, freeze=False, block=None, context=False):
    if (save and freeze) or (block and not freeze):
        raise ValueError("save only plastic states and intervene only in frozen copies")
    command = [binary, "--context" if context else "--pulses", initial_path]
    if save:
        command.extend(["--save", save])
    if freeze:
        command.append("--freeze")
        if block:
            command.append(block)
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
        def query(before, after, copy, span):
            packet = dict(before=str(before), after=str(after), copy=copy, span=span)
            print(journal.compact(packet), file=proc.stdin, flush=True)
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("no response from model")
            return json.loads(line)

        try:
            yield query, proc.pid
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
            raise
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("model process failed")


def run(state, parent, folder, seed, binary=BINARY, context=False, motor_tau=300, normalize=False):
    os.umask(0o077)
    if not context and (normalize or motor_tau != 300):
        raise ValueError("the width intervention and motor time require a context population")
    original = json.loads((parent / "meta.json").read_text())
    if context:
        from . import context_scale as scaling
        initial = folder / "initial.nvm"
    else:
        initial = parent / "adapted.nvm"
        require(original.get("adapt") and original["checkpoint"] == journal.fingerprint(initial),
                "expected an E4 checkpoint")
    require(original.get("completed")
            and original["hashes"]["journal.jsonl"] == journal.fingerprint(parent / "journal.jsonl"),
            "need an intact parent archive")
    iso = (state / "iso.sha256").read_text().split()[0]
    require((state / "machine.qcow2").is_file() and iso == original["iso"], "different guest")
    layout = original["layout"]
    require(layout in ("normal", "reverse"), "unknown wiring")
    table = KEYS if layout == "normal" else KEYS[::-1]
    folder.mkdir(parents=True)
    (folder / "frames").mkdir()
    learned = folder / "learned.nvm"
    files = ("echo/E5.md", "echo/sequence.py", "examples/echo.rs", "examples/echo/retina.rs",
             "examples/echo/pulses.rs", "Cargo.lock", "observatory/rig.py")
    equipment = dict(sequence=True, initial=original.get("checkpoint"), restart_at=272)
    trials = schedule(seed)
    if context:
        files = files + ("examples/echo/width.rs", "echo/context_scale.py", "echo/E6.md")
        equipment = scaling.prepare(parent, initial, binary, motor_tau)
        if normalize:
            equipment["normalize"] = True
        trials = scaling.schedule(seed)
    meta = dict(seed=seed, **equipment, layout=layout, binary=journal.fingerprint(binary),
                parent_seed=original["seed"], parent_journal=original["hashes"]["journal.jsonl"],
                threshold=0.25, iso=iso,
                revisions=versions(), sources={f: journal.fingerprint(ROOT / f) for f in files},
                created=time.time())
    journal.store(folder / "meta.json", meta)
    with session(state / "qmp.sock", timeout=900) as stream, tempfile.TemporaryDirectory() as temp, \
            (folder / "actions.jsonl").open("x") as actions, (folder / "journal.jsonl").open("x") as log, \
            ExitStack() as processes:
        snapshot(stream, name="large")
        camera = Recorder(state, folder)
        device = Device(stream, lambda e: print(journal.compact(e), file=actions, flush=True))
        before, after, base, answer = [Path(temp) / (k+".ppm") for k in ("a", "b", "c", "d")]

        def take(file):
            camera.check()
            request(stream, "screendump", filename=str(file))
            return now()

        def tap(key, origin="extern"):
            device.tap([key], origin, 0.045)
            time.sleep(0.11)

        with camera.capture():
            meta["clock"] = camera.start
            journal.store(folder / "meta.json", meta)
            time.sleep(0.8)
            previous = None
            try:
                for i, step in enumerate(trials):
                    if context:
                        phase, trial, slot, letter, span, final = step
                    else:
                        phase, trial, slot, letter = step
                        span = (600, WINDOW-600)[slot] if phase == "practice" else WINDOW
                        final = slot == (1 if phase == "practice" else SLOTS-1)
                    practice = phase == "practice"
                    if i in (0, meta["restart_at"]):
                        processes.close()
                        if i:
                            meta["checkpoint"] = journal.fingerprint(learned)
                            journal.store(folder / "meta.json", meta)
                        query, pid = processes.enter_context(pulses(
                            binary, initial if practice else learned,
                            save=learned if practice else None, freeze=not practice, context=context,
                            block="normalize" if normalize and not practice else None))
                        resources = Resources(pid)
                    if phase != previous:
                        if phase == "shift":
                            for _ in range(5):
                                tap("spc")
                        if phase == "zoom":
                            for _ in range(3):
                                device.tap(["ctrl", "minus"])
                                time.sleep(0.25)
                        previous = phase
                        time.sleep(0.6)
                    if not slot:
                        typed = 0
                        port = None
                    if practice or not slot:
                        t = take(before)
                        input_start = t
                        tap(letter, "exploration" if practice else "extern")
                        seen = take(after)
                    else:
                        # Reuse the two actual images around the preceding response.
                        # The timestep and image times are logged independently.
                        t = now()
                        input_start = ready
                        shutil.copyfile(base, before)
                        shutil.copyfile(answer, after)
                        seen = now()
                    copy = table.index(letter) if practice else port
                    net = query(before, after, copy, span)
                    decided = now()
                    port = copy if practice else net["choice"]
                    sent = table[port] if port is not None else None
                    if practice:
                        ready = t
                        shutil.copyfile(before, base)
                        captured = take(answer)
                    else:
                        if not slot:
                            tap("backspace")
                        ready = take(base)
                        if sent is not None:
                            tap(sent, "neuronal")
                        else:
                            time.sleep(0.16)
                        captured = take(answer)
                    typed += int(sent is not None)
                    if final:
                        for _ in range(typed):
                            tap("backspace")
                    row = dict(i=i, pid=pid, phase=phase, trial=trial, slot=slot, t=t, seen=seen,
                               input_start=input_start, input_end=seen if practice or not slot else prior_capture,
                               ready=ready, decided=decided, captured=captured,
                               port=port, copy=copy, sent=sent, expected=None if practice else letter, net=net,
                               system=resources.read(), sampled=now(),
                               before=journal.save_frame(folder, before), after=journal.save_frame(folder, after),
                               base=journal.save_frame(folder, base), answer=journal.save_frame(folder, answer))
                    prior_capture = captured
                    print(journal.compact(row), file=log, flush=True)
                    if (i+1) % (40 if context else 34) == 0 or i == (415 if context else 583):
                        print(folder.name, i+1, phase, net["routes"], flush=True)
            finally:
                device.release()
            time.sleep(1)
    meta.update(completed=time.time(), hashes={f: journal.fingerprint(folder / f)
                for f in ("actions.jsonl", "clock.jsonl", "guest.mp4", "journal.jsonl")})
    journal.store(folder / "meta.json", meta)


def verify_actions(folder, rows, meta):
    """Match both edges of every physical key and check causality of screen feedback."""
    events = list(map(json.loads, (folder / "actions.jsonl").read_text().splitlines()))
    cursor = 0
    last = meta["clock"]

    def tap(origin, keys, lower, upper):
        nonlocal cursor, last
        require(cursor+1 < len(events), "missing press or release")
        down, up = events[cursor:cursor+2]
        require(last <= down["t"] and lower <= down["t"] < up["t"] <= upper
                and down["type"] == up["type"] == "keys"
                and down["origin"] == up["origin"] == origin
                and down["values"] == keys and up["values"] == [], f"device action {cursor}")
        last = up["t"]
        cursor += 2

    lower = last
    previous = None
    trials = schedule(meta["seed"])
    if meta.get("context"):
        from .context_scale import schedule as context_schedule
        trials = context_schedule(meta["seed"])
    for i, (row, step) in enumerate(zip(rows, trials, strict=True)):
        phase, trial, slot, letter = step[:4]
        require((row["phase"], row["trial"], row["slot"]) == (phase, trial, slot), "wrong schedule")
        t, seen, decided, ready, captured, sampled = [row[k] for k in
            ("t", "seen", "decided", "ready", "captured", "sampled")]
        if phase != previous:
            if phase == "shift":
                for _ in range(5):
                    tap("extern", ["spc"], lower, t)
            if phase == "zoom":
                for _ in range(3):
                    tap("extern", ["ctrl", "minus"], lower, t)
            previous = phase
        if not slot:
            typed = 0
        practice = phase == "practice"
        if practice or not slot:
            require((row["input_start"], row["input_end"]) == (t, seen), "wrong stimulus clock")
            tap("exploration" if practice else "extern", [letter], t, seen)
        else:
            prior = rows[i-1]
            require((row["before"], row["after"], row["input_start"], row["input_end"], row["copy"]) ==
                    (prior["base"], prior["answer"], prior["ready"], prior["captured"], prior["port"]),
                    "feedback unrelated to previous movement")
        require(lower <= t <= seen <= decided <= captured <= sampled, "wrong measurement order")
        if practice:
            require(ready == t and row["sent"] == letter, "wrong practice key")
        else:
            require(decided <= ready <= captured, "response before decision")
            if not slot:
                tap("extern", ["backspace"], decided, ready)
            if row["sent"] is not None:
                tap("neuronal", [row["sent"]], ready, captured)
        typed += int(row["sent"] is not None)
        final = step[5] if meta.get("context") else slot == (1 if practice else SLOTS-1)
        if final:
            for _ in range(typed):
                tap("extern", ["backspace"], captured, sampled)
        lower = sampled
    require(cursor == len(events), "unaccounted device input")
    return cursor


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("parent", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("seed", type=int)
    parser.add_argument("--binary", type=Path, default=BINARY)
    parser.add_argument("--context", action="store_true", help="E6 with an E2a parent")
    parser.add_argument("--motor-tau", type=int, choices=(50, 300), default=300)
    parser.add_argument("--normalize", action="store_true", help="E6c frozen projection scaling")
    args = parser.parse_args()
    if not args.context and (args.motor_tau != 300 or args.normalize):
        parser.error("--motor-tau and --normalize require --context")
    run(args.state.resolve(), args.parent.resolve(), args.folder.resolve(), args.seed,
        args.binary.resolve(), args.context, args.motor_tau, args.normalize)
