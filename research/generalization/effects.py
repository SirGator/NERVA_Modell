"""Prespecified follow-up. Expose isolated actions at a second scale after the course.

The baseline cannot pass a valid enlarged key. Test whether a population
of effect cells preserves the original and the new rendering simultaneously.
Do not change the acceptance threshold. Modes and the one-vector control
are read from the exact same continued state. No command is demonstrated
at the second scale.
"""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from . import debian
from .course import clear, oracle, probe
from .native import BINARY, process


def design(competition=False, early=False):
    if competition:
        # Changed directory and initial state. The divided arm keeps exactly
        # the same afferents but removes sensory competition during readout.
        winner = "early" if early else "compete"
        for cue in ("q", "m"):
            for fault in ("none", "omit", "v", "j"):
                yield "move_zoom", "Documents", winner, cue, fault
            yield "move_zoom", "Documents", "divided", cue, "v"
            yield "base", "Music", winner, cue, "none"
            yield "zoom2", "Public", winner, cue, "none"
        return
    for cue in ("q", "m"):
        for view in ("move", "move_zoom"):
            for arm in ("modes", "mean", "held"):
                yield view, "Videos", arm, cue, "none"
        for fault in ("v", "j"):
            yield "move_zoom", "Public", "modes", cue, fault
        yield "zoom2", "Pictures", "modes", cue, "none"
        yield "joint", "Downloads", "modes", cue, "none"


def reconstruct(source, binary, output, tmp):
    # Rebuild the additional contacts only from the actual demonstration recordings.
    with process(binary, source, tmp, "--modes") as send:
        for record in map(json.loads, (source / "journal.jsonl").read_text().splitlines()):
            if "block" not in record:
                continue
            send("demonstrate", cue=record["pair"], plastic=True)
            for event in record["events"]:
                send("observe", frames=event["frames"], key=event["key"], plastic=True)
        send("save", path=str(output))
    rebuilt = json.loads(output.read_text())
    del rebuilt["modes"]
    if rebuilt != json.loads((source / "B-learn.json").read_text()):
        raise ValueError("unmatched core after reconstruction")


def options(arm):
    if arm == "early":
        return ["--early"]
    if arm == "mean":
        return []
    return ["--compete" if arm == "compete" else "--modes"]


def run(guest, source, folder, competition=False, early=False):
    competition |= early
    debian.require_branch(guest)
    original = debian.verify(source)
    if original["iso"] != (guest / "iso.sha256").read_text().split()[0]:
        raise ValueError("unmatched guest")
    meta = dict(snapshot=debian.lab.BASE, iso=original["iso"], origin=journal.fingerprint(source / "meta.json"),
                source=journal.fingerprint(Path(__file__)), states={}, competition=competition, early=early, design=list(design(competition, early)))
    with bench.record(guest, folder, debian.lab.BLANK) as (device, camera, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        binary = folder / "observer"
        shutil.copy2(BINARY, binary)
        meta["binary"] = journal.fingerprint(binary)
        start = folder / "start.json"
        reconstruct(source, binary, start, tmp)
        meta["start"] = journal.fingerprint(start)

        def capture():
            return debian.snap(take, folder, tmp)

        debian.setup(device, "zoom")
        rule = "--early" if early else "--compete" if competition else "--modes"
        with ExitStack() as stack:
            observers = {a: stack.enter_context(process(binary, folder, tmp, "--load", start, rule))
                         for a in ("active", "held")}
            for _ in range(2):
                for key in "vlwpsd":
                    clear(device)
                    for send in observers.values():
                        send("demonstrate", cue=None, plastic=False)
                    events = []
                    before = capture()
                    for action in ([key, "backspace"] if key == "v" else [key]):
                        device.tap([action], "demonstrator")
                        time.sleep(.12)
                        after = capture()
                        replies = {a: send("observe", key=action, frames=[before, after], plastic=a == "active")
                                   for a, send in observers.items()}
                        events.append(dict(frames=[before, after], key=action, replies=replies))
                        before = after
                    print(journal.compact(dict(block="effects", events=events)), file=log, flush=True)
            for a, send in observers.items():
                state = folder / f"{a}.json"
                meta["states"][state.name] = dict(info=send("save", path=str(state)), sha=journal.fingerprint(state))
                result = json.loads(state.read_text())
                prior = json.loads(start.read_text())
                if any(prior[k] != result[k] for k in ("contacts", "field")):
                    raise ValueError("the isolated exposure changed an action sequence or cue")
                if a == "held" and any(prior[k] != result[k] for k in ("effects", "modes")):
                    raise ValueError("held effect memory changed")
        journal.store(folder / "meta.json", meta)
        refs = {}
        for view, cwd, arm, cue, fault in design(competition, early):
            state = "held.json" if arm == "held" else "active.json"
            args = options(arm)
            debian.setup(device, view, cwd)
            with process(binary, folder, tmp, "--load", folder / state, *args) as send:
                row = probe(device, capture, send, cue, fault)
            if (view, cwd, cue) not in refs:
                debian.setup(device, view, cwd)
                refs[view, cwd, cue] = oracle(device, capture, cue)
            reference = refs[view, cwd, cue]
            print(journal.compact(dict(stage="effects", view=view, cwd=cwd, arm=arm,
                                       **row, reference=reference)), file=log, flush=True)
            print(view, cwd, arm, cue, fault, row["sent"],
                  reference[0] == row["start"], reference[1] == row["final"], flush=True)
    debian.finish(folder, meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("guest", "source", "folder"):
        parser.add_argument(name, type=lambda s: Path(s).resolve())
    parser.add_argument("--competition", action="store_true")
    parser.add_argument("--early", action="store_true")
    run(**vars(parser.parse_args()))
