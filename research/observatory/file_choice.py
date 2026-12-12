"""D01. Frozen E7 policies with a visible sentence and an empty terminal."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import random
import shutil
import tempfile
import time

from echo.run import KEYS, ROOT
from echo.sequence import pulses, SLOTS, WINDOW
from . import instruction, journal
from .live import versions
from .monitor import Resources
from .rig import Device, Recorder, now, request, session, snapshot

SOURCES = {"normal": "7711-normal", "reverse": "7713-reverse"}
TEMPLATES = ("Show the {} of this folder.", "Display the {} here.")
NOUNS = ("contents", "location")
BLANK = "sentenceDesk"


def schedule():
    cases = [(layout, condition, template.format(noun))
             for layout in SOURCES for condition in ("initial", "learned")
             for template in TEMPLATES for noun in NOUNS]
    random.Random(1901).shuffle(cases)
    return cases


def ports(layout):
    if layout not in SOURCES:
        raise ValueError("invalid keyboard")
    return (*KEYS[::1 if layout == "normal" else -1], "ret")


def write(device, text):
    for codes in instruction.keypresses(text):
        device.tap(codes)
        time.sleep(.045)


@contextmanager
def record(state, folder, name):
    os.umask(0o077)
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    with session(state/"qmp.sock", timeout=900) as stream, \
            (folder/"actions.jsonl").open("x") as actions, tempfile.TemporaryDirectory() as tmp:
        snapshot(stream, name=name)
        camera = Recorder(state, folder)
        device = Device(stream, lambda e: print(journal.compact(e), file=actions, flush=True))

        def take(file):
            camera.check()
            request(stream, "screendump", filename=str(file))
            return now()

        with camera.capture():
            time.sleep(1)
            try:
                yield device, camera, take, Path(tmp)
            finally:
                device.release()
            time.sleep(1)


def prepare(state, folder):
    """External equipment setup only. Save an empty document, then open a terminal."""
    with record(state, folder, "desktop") as (device, camera, take, tmp):
        device.configure_pointer()
        instruction.stationary_clock(device)
        instruction.display(device, 28, "caret")
        device.launch("mousepad")
        time.sleep(.6)
        instruction.display(device, 28, "font")
        device.tap(["ctrl", "shift", "s"])
        time.sleep(1)
        device.tap(["ctrl", "a"])
        write(device, instruction.DOCUMENT)
        time.sleep(.55)
        take(folder/"destination.ppm")
        device.tap(["ret"])
        time.sleep(2)
        take(folder/"saved.ppm")
        device.tap(["ctrl", "alt", "t"])
        time.sleep(2.5)
        take(folder/"blank.ppm")
        snapshot(device.stream, save=True, name=BLANK)


def arrange(state, folder):
    """Move the active terminal below the document's first line."""
    with record(state, folder, BLANK) as (device, camera, take, tmp):
        def move(x, y):
            device.move(round(x*32767/1279), round(y*32767/799), "extern", True)
            time.sleep(.25)

        move(350, 42)
        device.button("left", True, "extern")
        for i in range(1, 6):
            move(350 + 45*i, 42 + 36*i)
        device.button("left", False, "extern")
        move(1210, 680)
        time.sleep(1)
        take(folder/"empty.ppm")
        snapshot(device.stream, save=True, name="sentenceReady")


def show(device, text):
    instruction.validate(text)
    device.tap(["alt", "tab"])
    time.sleep(.55)
    write(device, text)
    device.tap(["ctrl", "s"])
    time.sleep(.55)
    device.tap(["alt", "tab"])
    time.sleep(1)


def verify(archive, iso):
    binary = archive/"echo"
    states = {}
    for layout, name in SOURCES.items():
        parent = archive/name
        meta = json.loads((parent/"meta.json").read_text())
        if (meta["layout"] != layout or meta["iso"] != iso or
                journal.fingerprint(binary) != meta["binary"] or
                meta["binary"] != "a3230c70d19ceb7b8401704212da3bacc4af11cad32f87d0ea5d801df47616aa"):
            raise ValueError("use the archived E7 pair of runs and offline guest")
        for condition, field in (("initial", "initial"), ("learned", "checkpoint")):
            path = parent/(condition+".nvm")
            if journal.fingerprint(path) != meta[field]:
                raise ValueError("E7 checkpoint changed")
            states[layout, condition] = path
    return binary, states


def run(state, archive, folder):
    iso = (state/"iso.sha256").read_text().split()[0]
    binary, states = verify(archive, iso)
    files = ("observatory/file_choice.py", "observatory/FILECHOICE.md", "observatory/rig.py",
             "observatory/instruction.py", "observatory/journal.py", "echo/sequence.py", "echo/run.py")
    meta = dict(iso=iso, revisions=versions(), binary=journal.fingerprint(binary),
                sources={f: journal.fingerprint(ROOT/f) for f in files},
                states={str(path.relative_to(archive)): journal.fingerprint(path) for path in states.values()},
                protocol="D01", preopened=True, frozen=True, teacher=False, span=WINDOW, created=time.time())
    with record(state, folder, "sentenceReady") as (device, camera, take, tmp), \
            (folder/"journal.jsonl").open("x") as log:
        meta["clock"] = camera.start
        journal.store(folder/"meta.json", meta)
        before, after, base, answer = [tmp/(k+".ppm") for k in "abcd"]
        for trial, (layout, condition, task) in enumerate(schedule()):
            table = ports(layout)
            device.log(dict(t=now(), origin="extern", type="snapshot", values=["sentenceReady"]))
            if trial:
                snapshot(device.stream, name="sentenceReady")
            time.sleep(.8)
            # Equalise the Xfce panel underline before the blank baseline.
            for _ in range(2):
                device.tap(["alt", "tab"])
                time.sleep(1)
            start = take(before)
            show(device, task)
            end = take(after)
            device.log(dict(t=now(), origin="extern", type="handover", values=[]))
            with pulses(binary, states[layout, condition], freeze=True, context=True) as (query, pid):
                resources = Resources(pid)
                copy = None
                for slot in range(SLOTS):
                    t = start if slot == 0 else now()
                    if slot:
                        start, end = ready, captured
                        shutil.copyfile(base, before)
                        shutil.copyfile(answer, after)
                    seen = end if slot == 0 else now()
                    net = query(before, after, copy, WINDOW)
                    decided = now()
                    port = net["choice"]
                    sent = None if port is None else table[port]
                    ready = take(base)
                    if sent is not None:
                        device.tap([sent], "neuronal")
                        time.sleep(.68 if sent == "ret" else .23)
                    else:
                        time.sleep(.26)
                    captured = take(answer)
                    row = dict(i=SLOTS*trial+slot, pid=pid, phase="test", layout=layout,
                               condition=condition, task=task, trial=trial, slot=slot, t=t,
                               input_start=start, input_end=end, seen=seen, decided=decided,
                               ready=ready, captured=captured, port=port, copy=copy, sent=sent,
                               net=net, system=resources.read(), sampled=now(),
                               before=journal.save_frame(folder, before), after=journal.save_frame(folder, after),
                               base=journal.save_frame(folder, base), answer=journal.save_frame(folder, answer))
                    print(journal.compact(row), file=log, flush=True)
                    copy = port
            time.sleep(1)
            print(folder.name, trial, layout, condition, flush=True)
    meta.update(completed=time.time(), hashes={f: journal.fingerprint(folder/f)
                for f in ("actions.jsonl", "clock.jsonl", "guest.mp4", "journal.jsonl")})
    journal.store(folder/"meta.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("folder", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare", action="store_true")
    group.add_argument("--arrange", action="store_true")
    group.add_argument("--archive", type=Path)
    args = parser.parse_args()
    if args.archive:
        run(args.state.resolve(), args.archive.resolve(), args.folder.resolve())
    else:
        (prepare if args.prepare else arrange)(args.state.resolve(), args.folder.resolve())
