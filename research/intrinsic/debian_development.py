"""Closed-loop Debian transfer with a frozen H275 model and optional checkpoint carry."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import random
import shutil
import time

import numpy as np

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from . import lookup_score, tolerance_build, tolerance_study
from .anticipation_study import header
from .audit import require
from .folder_lines import image, words
from .follow_lines import STEP, digest
from .hundred import budget, process, sizes
from .local_study import capture_turn
from .terminal_audit import N, TICKS


QUESTIONS = (
    tolerance_study.TASKS[49],
    tolerance_study.TASKS[50],
    "Take the initial character of the final directory name.",
    "Take the final character of the initial directory name.",
)
KNOWN = (("Bannx", "Ymint"), ("Banny", "Xmint"))
NAMES = (("Bexox", "Ymoor"), ("Bexoy", "Xmoor"))
TARGETS = (("Bexow", "Zmoor"), ("Bexoz", "Wmoor"))
WINDOWS = 17
HANDOVER = 9
START = tolerance_study.START
BASE = tolerance_study.desk.desk.BASE
BLANK = tolerance_study.desk.desk.old.old.BLANK


def design(stage):
    if stage == "transfer":
        cases = [(group, pair, offset + role)
                 for group, pairs, offset in (("baseline", KNOWN, 0), ("names", NAMES, 0),
                                              ("targets", TARGETS, 0), ("wording", KNOWN, 2))
                 for pair in pairs for role in range(2)]
        random.Random(20261214).shuffle(cases)
        return cases
    sequence = ((KNOWN[0], 0), (NAMES[1], 1), (KNOWN[1], 2), (KNOWN[0], 0))
    return [(group, pair, question) for group in ("reset", "carry")
            for pair, question in sequence]


def expected(pair, question):
    return pair[0][-1] if question % 2 else pair[1][0].lower()


def fixture(device, pair):
    snapshot(device.stream, name=BASE)
    time.sleep(.55)
    device.launch("thunar")
    time.sleep(.45)
    for name in pair:
        device.tap(["ctrl", "shift", "n"])
        time.sleep(.65)
        bench.write(device, name)
        device.tap(["ret"])
        time.sleep(1)
    device.tap(["alt", "f4"])
    time.sleep(1.2)


def present(device, question):
    if question < 2:
        tolerance_study.present(device, 49 + question)
        return
    write_question(device, QUESTIONS[question])


def write_question(device, sentence):
    instruction.validate(sentence)
    device.tap(["alt", "tab"])
    time.sleep(.65)
    device.tap(["ctrl", "a"])
    time.sleep(.15)
    bench.write(device, sentence)
    device.tap(["ctrl", "s"])
    time.sleep(.65)
    device.tap(["alt", "tab"])
    time.sleep(1)


def calibrate(device, take, tmp, folder, cases, present_question=present):
    """Record independent listing and question references after the last model exits."""
    screen = tmp / "reference.ppm"

    def frame():
        take(screen)
        return journal.save_frame(folder, screen)

    listings = []
    for pair in dict.fromkeys(pair for _, pair, _ in cases):
        device.log(dict(t=now(), origin="extern", type="oracle-list", values=pair))
        fixture(device, pair)
        for key in ("l", "s", "ret"):
            device.tap([key])
        time.sleep(.55)
        listings.append(dict(pair=pair, image=frame()))

    questions = {}
    for question in sorted({question for _, _, question in cases}):
        device.log(dict(t=now(), origin="extern", type="oracle-question", values=[question]))
        present_question(device, question)
        questions[question] = frame()
    return dict(listings=listings, questions=questions)


def preserved_prefix(previous_folder, folder, meta, log):
    prior = json.loads((previous_folder / "meta.json").read_text())
    prior_observer = prior.get("observer", prior["archive"]["joined"])
    require(prior["stage"] == meta["stage"] and prior["reference"] == meta["reference"]
            and prior["cases"] == json.loads(json.dumps(meta["cases"]))
            and prior_observer == meta["observer"], "different resumed design")
    complete = len(prior["runs"])
    require(0 < complete <= len(meta["cases"]), "no completed prefix to resume")
    with (previous_folder / "journal.jsonl").open() as stream:
        rows = [json.loads(line) for _, line in zip(range(complete*WINDOWS), stream)]
    require(len(rows) == complete*WINDOWS and all(row["i"] == i for i, row in enumerate(rows)),
            "incomplete archived prefix")
    for i, run_record in enumerate(prior["runs"]):
        name = f"{i:02d}.nvm"
        state = previous_folder / "states" / name
        require(journal.fingerprint(state) == run_record["after"], "changed archived checkpoint")
        shutil.copy2(state, folder / "states" / name)
    for key in {row[field] for row in rows for field in ("image", "sensor", "after")}:
        name = f"{key}.png"
        shutil.copy2(previous_folder / "frames" / name, folder / "frames" / name)
    for row in rows:
        print(journal.compact(row), file=log)
    log.flush()
    meta["resume"] = dict(segment=str(previous_folder), completed_trials=complete,
                          hashes={name: journal.fingerprint(previous_folder / name)
                                  for name in ("meta.json", "journal.jsonl", "actions.jsonl", "clock.jsonl", "guest.mp4")})
    meta["runs"] = prior["runs"]
    return complete


def run(origin, guest, folder, stage, resume=None, candidate=None):
    model = origin / "H275"
    reference = tolerance_build.verify(model)
    require(reference["iso"] == (guest / "iso.sha256").read_text().split()[0], "different Debian image")
    source = model / "course.nvm"
    observer = candidate or model / "joined"
    require(sizes(observer) == reference["dims"], "incompatible observer memory layout")
    cases = design(stage)
    meta = dict(stage=stage, cases=cases, questions=QUESTIONS, runs=[],
                reference=journal.fingerprint(model / "study.json"),
                archive=reference["artifacts"], observer=journal.fingerprint(observer),
                source=journal.fingerprint(Path(__file__)))
    peak = 0
    carry = None
    with bench.record(guest, folder, BLANK) as (device, camera, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        (folder / "states").mkdir()
        meta.update(clock=camera.start, devices=classroom.check_device(device.stream, guest, training=False))
        complete = preserved_prefix(resume, folder, meta, log) if resume else 0
        if complete and cases[complete-1][0] == "carry":
            last = meta["runs"][-1]
            carry = folder / "states" / f"{complete-1:02d}.nvm", last["end"], last["pending"]
        journal.store(folder / "meta.json", meta)
        for trial, (group, pair, question) in enumerate(cases[complete:], start=complete):
            old, start, previous = carry if group == "carry" and carry is not None else (source, START, [])
            save = folder / "states" / f"{trial:02d}.nvm"
            guard = budget(folder, N, reference["dims"], peak)
            before = journal.fingerprint(old)
            require(before == (meta["runs"][-1]["after"] if old != source else reference["parent"]["sha256"]),
                    "wrong neural checkpoint")
            device.log(dict(t=now(), origin="extern", type="fixture", values=[trial, *pair]))
            fixture(device, pair)
            require(journal.fingerprint(observer) == meta["observer"], "changed observer")
            with process(observer, N, old, save, expected_tick=start) as (info, query):
                resources = Resources(info["pid"])
                for slot in range(WINDOWS):
                    if slot == HANDOVER:
                        device.log(dict(t=now(), origin="extern", type="question", values=[trial, question]))
                        present(device, question)
                    role = "own" if slot else "preview"
                    obs = capture_turn(device, take, tmp, folder, query, previous, role, -1, slot, start + slot*TICKS)
                    row = dict(i=trial*WINDOWS + slot, trial=trial, slot=slot, group=group,
                               **obs, system=resources.read())
                    print(journal.compact(row), file=log, flush=True)
                    previous = row["sent"]
            peak = max(peak, info["peak"])
            require(info["peak"] < guard["reserve"], "unexpected memory use")
            endpoint = start + WINDOWS*TICKS
            digest_after = journal.fingerprint(save)
            meta["runs"].append(dict(trial=trial, start=start, end=endpoint,
                                     before=before, after=digest_after, info=info, pending=previous))
            journal.store(folder / "meta.json", meta)
            if group == "carry":
                carry = save, endpoint, previous
            print(f"{trial:02d} {group} {pair} question={question}", flush=True)
        meta["oracle"] = calibrate(device, take, tmp, folder, cases)
    meta["hashes"] = {p: journal.fingerprint(folder / p)
                      for p in ("actions.jsonl", "clock.jsonl", "journal.jsonl", "guest.mp4")}
    journal.store(folder / "meta.json", meta)


def score_trial(folder, rows, pair, question, listing, band, book):
    prefix, turns = rows[:HANDOVER], rows[HANDOVER:]
    command = [key for row in prefix for key in row["sent"]]
    response = [key for row in turns for key in row["sent"]]
    _, initial = image(folder, rows[0]["image"])
    visible_question, visible_listing = image(folder, turns[0]["image"])
    final_question, terminal = image(folder, turns[-1]["after"])
    require(np.array_equal(visible_question, band) and np.array_equal(final_question, band), "wrong visible question")
    clean = np.array_equal(initial[:STEP], book["prompt"]) and not initial[STEP:].any()
    listed = command == ["l", "s", "ret"] and np.array_equal(visible_listing, listing)
    retained = np.array_equal(terminal[:3*STEP], listing[:3*STEP]) and not terminal[4*STEP:].any()
    observed = book["letters"].get(digest(terminal[3*STEP:4*STEP])) if retained else None
    answer = expected(pair, question)
    return dict(expected=answer, command=command, response=response, visible_answer=observed,
                clean=clean, listing=listed, retained=retained,
                passed=bool(clean and listed and response == [answer] and observed == answer),
                binding=turns[0]["net"]["binding"]["fired"])


def verify_motor_events(folder, rows, meta):
    if "resume" in meta:
        resume = meta["resume"]
        archived = Path(resume["segment"])
        boundary = resume["completed_trials"]*WINDOWS
        prior = json.loads((archived / "meta.json").read_text())
        verify_motor_events(archived, rows[:boundary], prior)
        rows = rows[boundary:]
    if not rows:
        return
    # An interrupted recording can include part of a discarded final trial.
    with (folder / "actions.jsonl").open() as stream:
        events = [event for event in map(json.loads, stream) if event["origin"] == "neuronal"
                  and rows[0]["decided"] <= event["t"] <= rows[-1]["released"]]
    actions = [row for row in rows if row["sent"]]
    require(len(events) == 2*len(actions), "unmatched guest keyboard event")
    for row, down, up in zip(actions, events[::2], events[1::2], strict=True):
        require(down["type"] == up["type"] == "keys" and down["values"] == row["sent"] and not up["values"]
                and row["decided"] <= down["t"] < up["t"] <= row["released"], "different physical key tap")


def audit(origin, folder):
    meta = json.loads((folder / "meta.json").read_text())
    require(all(journal.fingerprint(folder / name) == signature for name, signature in meta["hashes"].items()),
            "changed guest record")
    if "resume" in meta:
        archived = Path(meta["resume"]["segment"])
        require(all(journal.fingerprint(archived / name) == signature
                    for name, signature in meta["resume"]["hashes"].items()), "changed archived segment")
    cases = design(meta["stage"])
    require(meta["cases"] == json.loads(json.dumps(cases)), "changed design")
    book = lookup_score.reference(origin / "H277")
    listings = {}
    for oracle in meta["oracle"]["listings"]:
        pair = tuple(oracle["pair"])
        block = image(folder, oracle["image"])[1]
        upper, lower = (words(block[j*STEP:(j+1)*STEP]) for j in (1, 2))
        require(len(upper) == len(lower) == 5 and len(upper[0]) == len(pair[0]) and len(lower[-1]) == len(pair[1]),
                "reference folder positions")
        middle = [word for pair in zip(upper, lower, strict=True) for word in pair][1:-1]
        require(all(np.array_equal(a,b) for a,b in zip(middle, book["home"], strict=True))
                and np.array_equal(block[:STEP], book["echo"])
                and np.array_equal(block[3*STEP:4*STEP], book["prompt"]), "reference listing differs")
        listings[pair] = block
    bands = {int(q): image(folder, key)[0] for q, key in meta["oracle"]["questions"].items()}
    require(len({band.tobytes() for band in bands.values()}) == len(bands), "ambiguous questions")
    require(len({digest(listing) for listing in listings.values()}) == len(listings), "ambiguous listings")
    rows = [json.loads(line) for line in (folder / "journal.jsonl").open()]
    require(len(rows) == len(cases)*WINDOWS, "missing trial windows")
    verify_motor_events(folder, rows, meta)
    source = origin / "H275/course.nvm"
    baseline = header(source)
    frozen_fields = ("prediction", "source", "required", "binding")
    results = []
    for i, ((group, pair, question), run_record) in enumerate(zip(cases, meta["runs"], strict=True)):
        batch = rows[i*WINDOWS:(i+1)*WINDOWS]
        save = folder / "states" / f"{i:02d}.nvm"
        checkpoint = header(save)
        carried = group == "carry" and i > 0 and cases[i-1][0] == "carry"
        prior = meta["runs"][i-1] if carried else None
        start = prior["end"] if prior else START
        before = prior["after"] if prior else meta["archive"]["course.nvm"]
        require(run_record["start"] == start and run_record["end"] == start + WINDOWS*TICKS
                and run_record["before"] == before and run_record["after"] == journal.fingerprint(save)
                and checkpoint["tick"] == run_record["end"]
                and all(checkpoint[field] == baseline[field] for field in frozen_fields), "checkpoint continuity")
        previous = prior["pending"] if prior else []
        for slot, row in enumerate(batch):
            require((row["trial"], row["slot"], row["group"], row["executed"]) == (i, slot, group, previous)
                    and row["sent"] == (row["net"]["keys"] if slot else []) and not row["external"], "wrong action history")
            previous = row["sent"]
        results.append(dict(trial=i, group=group, pair=pair, question=QUESTIONS[question], start=start, carried=carried,
                            **score_trial(folder, batch, pair, question, listings[pair], bands[question], book)))
    counts = Counter(row["group"] for row in results)
    summary = {group: dict(total=total, listings=sum(r["listing"] for r in results if r["group"] == group),
                           passed=sum(r["passed"] for r in results if r["group"] == group))
               for group, total in counts.items()}
    journal.store(folder / "audit.json", dict(summary=summary, results=results))
    print(summary, flush=True)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("transfer", "continuity", "audit"))
    parser.add_argument("origin", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--guest", type=Path)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--candidate", type=Path,
                        help="compare one compatible observer with the unchanged H275 snapshot and guest design")
    args = parser.parse_args()
    origin, folder = args.origin.resolve(), args.output.resolve()
    if args.stage != "audit":
        if args.guest is None:
            parser.error("a live Debian guest is required")
        run(origin, args.guest.resolve(), folder, args.stage,
            args.resume.resolve() if args.resume else None, args.candidate.resolve() if args.candidate else None)
    audit(origin, folder)


if __name__ == "__main__":
    main()
