"""Live H277 tasks on a physically moved and zoomed Debian terminal."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import random
import time

import numpy as np

from observatory import classroom, file_choice as bench, journal
from observatory.rig import now
from . import debian_development as lab, tolerance_build
from .audit import require
from .hundred import budget, process
from .local_study import capture_turn
from .terminal_audit import N, TICKS, pixels


def design():
    offsets = [(-48, -24), (36, -16), (-20, 12), (44, 18)]
    random.Random(20261215).shuffle(offsets)
    roles = [(pair, question) for pair in lab.KNOWN for question in (0, 1)]
    return [("move", pair, q, offset) for (pair, q), offset in zip(roles, offsets, strict=True)] + [
        ("zoom", pair, q, (0, 0)) for pair, q in roles]


def move(device, x, y):
    device.move(round(x*32767/1279), round(y*32767/799), "extern", absolute=True)
    time.sleep(.25)


def transform(device, kind, offset):
    if kind == "move":
        x, y = 520, 223
        dx, dy = offset
        move(device, x, y)
        device.button("left", True, "extern")
        move(device, x + dx*2, y + dy*2)
        move(device, x + dx, y + dy)
        device.button("left", False, "extern")
        move(device, 1210, 680)
    else:
        device.tap(["ctrl", "shift", "equal"])
    time.sleep(.6)


def screen(folder, key):
    return np.frombuffer(pixels(folder, key), np.uint8).reshape(800, 1280, 3)


def viewport(image):
    black = np.all(image == 0, axis=2)
    heavy_rows = np.flatnonzero(black.sum(axis=1) > 600)
    require(len(heavy_rows) > 250, "terminal viewport missing")
    columns = np.flatnonzero(black[heavy_rows].mean(axis=0) > .85)
    require(len(columns) > 600, "terminal viewport too narrow")
    return int(heavy_rows[0]), int(heavy_rows[-1]) + 1, int(columns[0]), int(columns[-1]) + 1


def audit(folder, origin):
    meta = json.loads((folder / "meta.json").read_text())
    require(all(journal.fingerprint(folder / name) == digest for name, digest in meta["hashes"].items()),
            "changed guest record")
    original = origin / "H277/tests"
    first = json.loads((original / "journal.jsonl").open().readline())
    baseline = screen(original, first["image"])
    by, be, bx, br = viewport(baseline)
    original_prompt = baseline[by:by+60, bx:bx+260]
    with (folder / "journal.jsonl").open() as log:
        rows = [json.loads(line) for line in log]
    cases = design()
    require(len(rows) == len(cases)*lab.WINDOWS, "missing trial windows")
    lab.verify_motor_events(folder, rows, meta)
    entries = []
    for i, ((kind, pair, question, offset), refs) in enumerate(zip(cases, meta["references"], strict=True)):
        batch = rows[i*lab.WINDOWS:(i+1)*lab.WINDOWS]
        neutral, listed, answer = [screen(folder, refs[key]) for key in ("initial", "listed", "answer")]
        y, end, x, right = viewport(neutral)
        if kind == "move":
            dx, dy = offset
            measured = (x-bx, y-by)
            require(abs(measured[0]-dx) <= 3 and abs(measured[1]-dy) <= 3 and
                    np.array_equal(neutral[y:y+60, x:x+260], original_prompt), "different window translation")
        else:
            measured = (x-bx, y-by)
            require(not np.array_equal(neutral[y:y+60, x:x+260], original_prompt), "terminal did not zoom")
        rect = np.s_[y:end, x:right]
        band = np.s_[80:135]
        initial = screen(folder, batch[0]["image"])
        handover = screen(folder, batch[lab.HANDOVER]["image"])
        final = screen(folder, batch[-1]["after"])
        require(np.array_equal(initial[rect], neutral[rect]) and np.array_equal(handover[band], answer[band]),
                "unmatched display at handover")
        command = [key for row in batch[:lab.HANDOVER] for key in row["sent"]]
        keys = [key for row in batch[lab.HANDOVER:] for key in row["sent"]]
        visible_list = np.array_equal(handover[rect], listed[rect])
        visible_answer = np.array_equal(final[rect], answer[rect])
        passed = command == ["l", "s", "ret"] and visible_list and keys == [lab.expected(pair, question)] and visible_answer
        entries.append(dict(trial=i, kind=kind, pair=pair, question=question, offset=measured,
                            viewport=[y, end, x, right], expected=lab.expected(pair, question),
                            command=command, response=keys, listing=visible_list, visible_answer=visible_answer,
                            passed=passed, baseline_viewport=[by, be, bx, br]))
    counts = Counter(entry["kind"] for entry in entries)
    summary = {k: dict(total=n, listed=sum(e["listing"] for e in entries if e["kind"] == k),
                       passed=sum(e["passed"] for e in entries if e["kind"] == k)) for k, n in counts.items()}
    journal.store(folder / "audit.json", dict(summary=summary, entries=entries))
    print(summary, flush=True)


def run(origin, guest, folder):
    model = origin / "H275"
    reference = tolerance_build.verify(model)
    require(reference["iso"] == (guest / "iso.sha256").read_text().split()[0], "different Debian image")
    cases = design()
    meta = dict(cases=cases, source=journal.fingerprint(Path(__file__)), runs=[], references=[])
    with bench.record(guest, folder, lab.BLANK) as (device, camera, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        journal.store(folder / "meta.json", meta)
        for i, (kind, pair, question, offset) in enumerate(cases):
            budget(folder, N, reference["dims"], 0)
            lab.fixture(device, pair)
            transform(device, kind, offset)
            previous = []
            with process(model / "joined", N, model / "course.nvm", expected_tick=lab.START) as (info, query):
                for slot in range(lab.WINDOWS):
                    if slot == lab.HANDOVER:
                        lab.present(device, question)
                    role = "own" if slot else "preview"
                    obs = capture_turn(device, take, tmp, folder, query, previous, role, -1, slot, lab.START+slot*TICKS)
                    print(journal.compact(dict(trial=i, slot=slot, **obs)), file=log, flush=True)
                    previous = obs["sent"]
            meta["runs"].append(info)
            journal.store(folder / "meta.json", meta)
            print(i, kind, offset, question, flush=True)

        frame = tmp / "view-oracle.ppm"

        def capture():
            take(frame)
            return journal.save_frame(folder, frame)

        for kind, pair, question, offset in cases:
            lab.fixture(device, pair)
            transform(device, kind, offset)
            initial = capture()
            for key in ("l", "s", "ret"):
                device.tap([key])
            time.sleep(.55)
            listing = capture()
            lab.present(device, question)
            device.tap([lab.expected(pair, question)])
            time.sleep(.35)
            meta["references"].append(dict(initial=initial, listed=listing, answer=capture()))
    meta["hashes"] = {p: journal.fingerprint(folder / p)
                      for p in ("actions.jsonl", "clock.jsonl", "journal.jsonl", "guest.mp4")}
    journal.store(folder / "meta.json", meta)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--guest", type=Path)
    args = parser.parse_args()
    origin, folder = args.origin.resolve(), args.output.resolve()
    if args.guest:
        run(origin, args.guest.resolve(), folder)
    audit(folder, origin)
