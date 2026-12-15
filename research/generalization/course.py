"""Prospective Debian course. Only the model proposes actions during each test."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from . import debian
from .native import BINARY, process

COMMANDS = {"q": "ls", "m": "pwd"}
PAIR = ("q   m", "m   q")
ARMS = ("learn", "frozen", "freeze_b")
PLAN = Path(__file__).with_name("PLAN.md")


def cases():
    yield "before", "move", "Documents", [(a, c, "none") for a in ("learn", "frozen") for c in COMMANDS]
    yield "before", "base", "Music", [("learn", c, "none") for c in COMMANDS]
    yield "after", "base", "Public", [(a, c, "none") for a in ARMS for c in COMMANDS]
    yield "after", "move", "Pictures", [(a, c, "none") for a in ("learn", "freeze_b") for c in COMMANDS]
    yield "after", "move", "Videos", [(a, c, "none") for a in ("cut0", "cut1") for c in COMMANDS]
    yield "after", "base", "Downloads", [(a, c, "none") for a in ("learn", "reverse") for c in PAIR]
    yield "after", "move", "Templates", [("learn", c, "none") for c in PAIR]
    yield "after", "move", "Public", [(a, c, fault) for fault in ("none", "omit", "v", "j")
                                      for c in COMMANDS for a in ("learn", "open")]
    yield "after", "zoom", "Music", [(a, c, "none") for a in ("learn", "open") for c in COMMANDS]
    yield "after", "joint", "Desktop", [(a, c, "none") for a in ("learn", "open") for c in COMMANDS]


def clear(device):
    device.tap(["ctrl", "u"])
    device.tap(["ctrl", "l"])
    time.sleep(.17)


def edited(line, key):
    if key == "backspace":
        return line[:-1]
    if len(key) == 1 and key in "abcdefghijklmnopqrstuvwxyz":
        return line + key
    raise ValueError("unexpected physical output")


def options(arm):
    return {"cut0": ["--cut", "0"], "cut1": ["--cut", "1"],
            "open": ["--open-loop"], "reverse": ["--reverse"]}.get(arm, [])


def probe(device, capture, send, cue, fault):
    clear(device)
    pair = debian.stimulus(device, capture, cue)
    decision = send("start", cue=pair)
    start = before = capture()
    decisions, sent, frames = [decision], [], []
    line = ""
    blocked = disrupted = False
    for i in range(12):
        key = decision["key"]
        if key is None:
            break
        if i == 1 and fault != "none":
            disrupted = True
            key = None if fault == "omit" else fault
        if key == "ret" and line not in COMMANDS.values():
            blocked = True
            break
        if key is not None:
            line = "" if key == "ret" else edited(line, key)
            device.tap([key], "perturbation" if i == 1 and disrupted else "neuronal")
            sent.append(key)
        time.sleep(.12)
        after = capture()
        frames.append([before, after])
        decision = send("feedback", frames=frames[-1])
        decisions.append(decision)
        before = after
    return dict(cue=cue, fault=fault, pair=pair, decisions=decisions, sent=sent, frames=frames,
                blocked=blocked, disrupted=disrupted, start=start, final=before)


def oracle(device, capture, cue):
    clear(device)
    initial = capture()
    for symbol in cue.split():
        bench.write(device, COMMANDS[symbol])
        device.tap(["ret"], "oracle")
        time.sleep(.28)
    return [initial, capture()]


def train(device, capture, observers, block, log):
    plastic = {a: a == "learn" or (a == "freeze_b" and block == "A") for a in observers}
    sequences = [(None, ["v", "backspace"]), ("q", ["l", "s", "ret"])] if block == "A" else [
        ("m", ["p", "w", "d", "ret"])]
    for cue, keys in sequences:
        for _ in range(2):
            clear(device)
            pair = debian.stimulus(device, capture, cue) if cue else None
            initial = {arm: send("demonstrate", cue=pair, plastic=plastic[arm])
                       for arm, send in observers.items()}
            before = capture()
            events = []
            for key in keys:
                device.tap([key], "demonstrator")
                time.sleep(.12)
                after = capture()
                replies = {arm: send("observe", frames=[before, after], key=key, plastic=plastic[arm])
                           for arm, send in observers.items()}
                events.append(dict(key=key, frames=[before, after], replies=replies))
                before = after
            print(journal.compact(dict(block=block, cue=cue, pair=pair, plastic=plastic,
                                       initial=initial, events=events)), file=log, flush=True)


def run(guest, folder):
    debian.require_branch(guest)
    meta = dict(snapshot=debian.lab.BASE, iso=(guest / "iso.sha256").read_text().split()[0],
                plan=journal.fingerprint(PLAN), states={}, sources={
                    name: journal.fingerprint(Path(__file__).with_name(name))
                    for name in ("course.py", "native.py", "debian.py")})
    with bench.record(guest, folder, debian.lab.BLANK) as (device, camera, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        binary = folder / "observer"
        shutil.copy2(BINARY, binary)
        meta["binary"] = journal.fingerprint(binary)

        def capture():
            return debian.snap(take, folder, tmp)

        for stage, block, directory in [("before", "A", None), ("after", "B", "Desktop")]:
            debian.setup(device, "base", directory)
            with ExitStack() as stack:
                observers = {a: stack.enter_context(process(binary, folder, tmp, *(
                    ["--load", folder / f"A-{a}.json"] if block == "B" else []))) for a in ARMS}
                train(device, capture, observers, block, log)
                for arm, send in observers.items():
                    state = folder / f"{block}-{arm}.json"
                    meta["states"][state.name] = dict(info=send("save", path=str(state)),
                                                      sha=journal.fingerprint(state))
                journal.store(folder / "meta.json", meta)
            for phase, view, cwd, trials in cases():
                if phase != stage:
                    continue
                debian.setup(device, view, cwd)
                results = []
                for arm, cue, fault in trials:
                    name = arm if arm in ARMS else "learn"
                    with process(binary, folder, tmp, "--load", folder / f"{block}-{name}.json",
                                 *options(arm)) as send:
                        row = probe(device, capture, send, cue, fault)
                    results.append(dict(stage=stage, view=view, cwd=cwd, arm=arm, **row))
                    print(stage, view, cwd, arm, cue, fault, row["sent"], flush=True)
                # Independent physical references are captured only after every process exits.
                refs = {c: oracle(device, capture, c) for c in dict.fromkeys(r["cue"] for r in results)}
                for r in results:
                    print(journal.compact(dict(**r, reference=refs[r["cue"]])), file=log, flush=True)
    debian.finish(folder, meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guest", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    run(args.guest.resolve(), args.folder.resolve())
