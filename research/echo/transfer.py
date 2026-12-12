"""E3 facilitator and device checks. No target, setup event or score enters the circuit."""
import json
from pathlib import Path
import random
import tempfile
import time

from observatory import journal
from .audit import require, verify_actions as verify_parent, winner
from .run import KEYS, circuit


def schedule(seed):
    rng = random.Random(seed)
    for phase in ("chain", "cursor", "font"):
        for index in rng.sample(range(len(KEYS)), len(KEYS)):
            yield phase, index


def prepare(binary, parent, destination, meta):
    """Continue the trusted midpoint only up to the last exploration event."""
    source = json.loads((parent / "meta.json").read_text())
    require(source.get("completed") and source.get("noise") and source["restart_at"] == 312,
            "need a completed E2b recording")
    require(source["binary"] == journal.fingerprint(binary) == meta["binary"], "use matching build")
    require(source["layout"] == meta["layout"] and source["iso"] == meta["iso"], "layout or guest changed")
    for name in ("journal.jsonl", "clock.jsonl", "actions.jsonl", "guest.mp4"):
        require(journal.fingerprint(parent / name) == source["hashes"][name], name)
    rows = list(journal.entries(parent))
    verify_parent(parent, rows, source)
    require(not destination.exists(), "checkpoint already exists")
    with tempfile.TemporaryDirectory() as temp, circuit(
            binary, resume=parent / "midway.nvm", save=destination, save_at=624) as (query, _):
        for row in rows[312:624]:
            require(query.exploration() == row["noise"], "different exploration")
            paths = [Path(temp) / name for name in ("a.ppm", "b.ppm")]
            for key, path in zip(("before", "after"), paths):
                journal.restore_frame(parent, row[key], path)
            require(query(*paths, row["port"]) == row["net"], "different neural trajectory")
    meta.update(transfer=True, parent_seed=source["seed"], parent_journal=source["hashes"]["journal.jsonl"],
                depression=source["depression"], checkpoint=journal.fingerprint(destination))


def setup(phase):
    """Fixed GUI actions for the 1280 × 800 English Xfce lab. No typing into the terminal."""
    if phase == "chain":
        return
    if phase == "cursor":
        for _ in KEYS:
            yield ("backspace",)
    yield ("alt", "e")
    yield (125, 208)  # Preferences
    yield (804, 646)  # Cursor shape
    if phase == "cursor":
        yield (508, 677)  # I-Beam
    elif phase == "font":
        yield (508, 615)  # Block
        yield (484, 104)  # Appearance
        yield (650, 174)  # Font chooser
        yield (653, 524)  # Nimbus Mono PS Regular
        yield (810, 675)  # Select
    else:
        raise ValueError("unknown phase")
    yield (920, 761)  # Close
    yield (1270, 782, "move")
    if phase == "font":
        for _ in range(7):
            yield ("ctrl", "shift", "equal")


def absolute(x, y):
    return [round(x*32767/1279), round(y*32767/799)]


def configure(device, phase):
    for step in setup(phase):
        if isinstance(step[0], int):
            device.move(*absolute(*step[:2]), "extern", True)
            time.sleep(0.20)
            if len(step) == 2:
                device.click("left", "extern")
            time.sleep(0.50)
        else:
            device.tap(step)
            time.sleep(0.10 if step == ("backspace",) else 0.35)


def verify_actions(folder, rows, meta):
    events = list(map(json.loads, (folder / "actions.jsonl").read_text().splitlines()))
    position = 0
    last = meta["clock"]
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    require(meta.get("transfer") and meta["layout"] in ("normal", "reverse"), "transfer protocol")

    def event(kind, values, start, stop, origin="extern"):
        nonlocal position, last
        require(position < len(events), "missing event")
        e = events[position]
        require(last <= e["t"] and start <= e["t"] <= stop and e["origin"] == origin
                and e["type"] == kind and e["values"] == values, f"device event {position}")
        position += 1
        last = e["t"]

    def tap(keys, start, stop, origin="extern"):
        event("keys", list(keys), start, stop, origin)
        event("keys", [], start, stop, origin)

    previous = None
    lower = last
    for i, ((phase, index), row) in enumerate(zip(schedule(meta["seed"]), rows, strict=True)):
        start, seen, decision, capture = (row[k] for k in ("t", "seen", "decided", "captured"))
        require(lower <= start <= seen <= decision <= capture <= row["sampled"], "inconsistent clock")
        require((row["i"], row["phase"], row["expected"]) == (i, phase, KEYS[index]), "trial order")
        if phase != previous:
            for step in setup(phase):
                if isinstance(step[0], int):
                    event("abs", absolute(*step[:2]), lower, start)
                    if len(step) == 2:
                        for down in (True, False):
                            event("button", ["left", down], lower, start)
                else:
                    tap(step, lower, start)
            previous = phase
        tap([KEYS[index]], start, seen)
        tap(["backspace"], decision, capture)
        port = winner(row["net"]["drive"])
        sent = None if port is None else table[port]
        require((row["net"]["choice"], row["port"], row["sent"]) == (port, port, sent), "response")
        if sent is not None:
            tap([sent], decision, capture, "neuronal")
            if phase != "chain":
                tap(["backspace"], capture, row["sampled"])
        lower = row["sampled"]
    require(position == len(events), "extra events")
    return position
