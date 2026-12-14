"""Closed-loop recovery from a missing or substituted keystroke in Debian."""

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
from . import debian_development as lab, lookup_score, need_score, tolerance_build
from .audit import require
from .folder_lines import image
from .follow_lines import STEP, digest
from .hundred import budget, process
from .hundred_audit import exact
from .local_study import capture_turn
from .sequence_origin import archive
from .terminal_audit import N, TICKS
from .tolerance_audit import PAIRS, PLAN


ARMS = ("intact", "omit-honest", "omit-copy", "substitute-copy", "omit-command")
EVIDENCE_ARMS = ("intact", "pass-no-copy", "omit-honest", "omit-copy")


def design(index, stage="repair"):
    if stage == "evidence":
        cases = [(arm, pair, 0) for arm in EVIDENCE_ARMS for pair in lab.NAMES]
        random.Random(20261217).shuffle(cases)
        return cases
    cases = [(arm, lab.KNOWN[index], question) for arm in ARMS for question in (0, 1)]
    random.Random(20261216 + index).shuffle(cases)
    return cases


def delivery(arm, slot, requested, answer):
    """The intervention can change delivery or its return copy without solving the task."""
    affected = slot == (2 if arm == "omit-command" else lab.HANDOVER)
    target = "s" if arm == "omit-command" else answer
    if arm == "intact" or not affected or requested != [target]:
        return requested, requested, False
    if arm == "pass-no-copy":
        return requested, [], True
    physical = ["y" if answer == "x" else "x"] if arm == "substitute-copy" else []
    return physical, [] if arm == "omit-honest" else requested, True


class Keyboard:
    def __init__(self, device, arm, slot, answer):
        self.device = device
        self.arm = arm
        self.slot = slot
        self.answer = answer
        self.physical = []
        self.feedback = []
        self.applied = False

    def tap(self, keys, origin, seconds):
        require(origin == "neuronal", "unexpected key source in the neural window")
        self.physical, self.feedback, self.applied = delivery(self.arm, self.slot, keys, self.answer)
        if self.applied:
            self.device.log(dict(t=now(), origin="extern", type="motor-intervention",
                                 values=[self.arm, self.slot, keys, self.physical, self.feedback]))
        if self.physical:
            name = actuator(self.arm, self.applied)
            self.device.tap(self.physical, name, seconds)
        else:
            time.sleep(seconds)


def actuator(arm, applied):
    if not applied:
        return "neuronal"
    return "copy-block" if arm == "pass-no-copy" else "substitution"


def run(origin, guest, folder, index, stage, transfer):
    model = origin / "H275"
    verified = tolerance_build.verify(model)
    require(verified["iso"] == (guest / "iso.sha256").read_text().split()[0], "different Debian image")
    cases = design(index, stage)
    anchor = origin / "H277/tests" if transfer is None else transfer
    meta = dict(index=index, stage=stage, cases=cases, inputs=verified["artifacts"],
                reference=journal.fingerprint(anchor / "audit.json"), runs=[])
    with bench.record(guest, folder, lab.BLANK) as (device, camera, take, tmp), \
            (folder / "journal.jsonl").open("x") as log:
        meta["devices"] = classroom.check_device(device.stream, guest, training=False)
        journal.store(folder / "meta.json", meta)
        peak = 0
        for i, (arm, pair, question) in enumerate(cases):
            guard = budget(folder, N, verified["dims"], peak)
            require(journal.fingerprint(model / "course.nvm") == verified["parent"]["sha256"], "changed seed state")
            lab.fixture(device, pair)
            previous = []
            with process(model / "joined", N, model / "course.nvm", expected_tick=lab.START) as (info, query):
                for slot in range(lab.WINDOWS):
                    if slot == lab.HANDOVER:
                        lab.present(device, question)
                    channel = Keyboard(device, arm, slot, lab.expected(pair, question))
                    obs = capture_turn(channel, take, tmp, folder, query, previous,
                                       "own" if slot else "preview", -1, slot, lab.START + slot*TICKS)
                    intended = obs["sent"]
                    obs["sent"] = channel.physical
                    print(journal.compact(dict(i=i*lab.WINDOWS+slot, trial=i, slot=slot, arm=arm,
                                               intended=intended, feedback=channel.feedback,
                                               applied=channel.applied, **obs)), file=log, flush=True)
                    previous = channel.feedback
            peak = max(peak, info["peak"])
            require(peak < guard["reserve"], "unexpected memory use")
            meta["runs"].append(info)
            journal.store(folder / "meta.json", meta)
            print(i, arm, question, flush=True)
    meta["hashes"] = {p: journal.fingerprint(folder / p)
                      for p in ("actions.jsonl", "clock.jsonl", "journal.jsonl", "guest.mp4")}
    journal.store(folder / "meta.json", meta)


def compare_images(folder, rows, gold, band, book, target):
    band_seen, start = image(folder, rows[lab.HANDOVER]["image"])
    require(np.array_equal(band_seen, band), "different physical question")
    end_band, end = image(folder, rows[-1]["after"])
    candidate_lines = [line for line in range(1, start.shape[0]//STEP - 2)
                       if np.array_equal(start[(line-1)*STEP:(line+2)*STEP], gold[:3*STEP])
                       and np.array_equal(start[(line+2)*STEP:(line+3)*STEP], book["prompt"])]
    last = candidate_lines[-1] + 2 if candidate_lines else None
    expected_visible = last is not None and np.array_equal(end_band, band) and np.array_equal(
        start[:last*STEP], end[:last*STEP]) and book["letters"].get(digest(end[last*STEP:(last+1)*STEP])) == target
    _, submitted, _ = need_score.transcribe(rows[:lab.HANDOVER])
    listed = last is not None and any(item["text"] == "ls" for item in submitted)
    answer, answer_submissions, corrections = need_score.transcribe(rows[lab.HANDOVER:])
    return dict(listed=listed, submitted=[item["text"] for item in submitted], answer=answer,
                answer_submissions=[item["text"] for item in answer_submissions], corrections=corrections,
                visible_answer=expected_visible,
                passed=bool(listed and answer == target and not answer_submissions and expected_visible))


def verify_intervention(folder, rows, arm, target, book):
    previous = []
    for slot, row in enumerate(rows):
        intended = row["net"]["keys"] if slot else []
        physical, copied, applied = delivery(arm, slot, intended, target)
        require((row["slot"], row["intended"], row["executed"], row["sent"], row["feedback"], row["applied"])
                == (slot, intended, previous, physical, copied, applied), "incorrect action or feedback")
        previous = copied
    applied_rows = [row for row in rows if row["applied"]]
    if not applied_rows:
        return False
    affected, = applied_rows
    before = image(folder, affected["image"])[1]
    after = image(folder, affected["after"])[1]
    if arm in ("substitute-copy", "pass-no-copy"):
        line = slice(3*STEP, 4*STEP)
        require(book["letters"].get(digest(after[line])) == affected["sent"][0]
                and np.array_equal(before[:line.start], after[:line.start]), "substitution not visible")
    else:
        require(np.array_equal(before, after), "discarded pulse changed the terminal")
    return True


def audit(origin, folder, transfer=None):
    meta = json.loads((folder / "meta.json").read_text())
    require(all(journal.fingerprint(folder / p) == h for p, h in meta["hashes"].items()), "changed record")
    original = origin / "H277"
    if transfer is None:
        anchor = original / "tests"
        _, _, references = archive(original, "tests")
        trials = {(PAIRS[pair], q-49): i for i, (pair, q) in enumerate(PLAN)}
    else:
        anchor = transfer
        transfer_meta = json.loads((transfer / "meta.json").read_text())
        transfer_audit = json.loads((transfer / "audit.json").read_text())
        require(transfer_meta["hashes"]["journal.jsonl"] == journal.fingerprint(transfer / "journal.jsonl"),
                "changed transfer observations")
        trials = {(tuple(case[1]), case[2]): i for i, case in enumerate(transfer_meta["cases"])
                  if case[0] == "names" and transfer_audit["results"][i]["passed"]}
        with (transfer / "journal.jsonl").open() as stream:
            references = [json.loads(line) for line in stream]
    require(meta["reference"] == journal.fingerprint(anchor / "audit.json"), "changed oracle")
    book = lookup_score.reference(original)
    cases = design(meta["index"], meta.get("stage", "repair"))
    require(meta["cases"] == json.loads(json.dumps(cases)), "changed experiment design")
    with (folder / "journal.jsonl").open() as stream:
        rows = [json.loads(line) for line in stream]
    require(len(rows) == len(cases)*lab.WINDOWS, "missing trial windows")
    with (folder / "actions.jsonl").open() as stream:
        events = [event for event in map(json.loads, stream)
                  if event["origin"] in ("neuronal", "substitution", "copy-block")]
    tapped = [row for row in rows if row["sent"]]
    require(len(events) == 2*len(tapped), "unmatched guest keyboard event")
    for row, down, up in zip(tapped, events[::2], events[1::2], strict=True):
        name = actuator(row["arm"], row["applied"])
        require(down["values"] == row["sent"] and not up["values"] and down["origin"] == up["origin"] == name
                and row["decided"] <= down["t"] < up["t"] <= row["released"], "different physical keyboard event")
    controls = {(pair, question): rows[i*lab.WINDOWS:(i+1)*lab.WINDOWS]
                for i, (arm, pair, question) in enumerate(cases) if arm == "intact"}
    results = []
    for i, (arm, pair, question) in enumerate(cases):
        batch = rows[i*lab.WINDOWS:(i+1)*lab.WINDOWS]
        oracle = trials[pair, question]
        band, gold = image(anchor, references[oracle*lab.WINDOWS+lab.HANDOVER]["image"])
        target = lab.expected(pair, question)
        applied = verify_intervention(folder, batch, arm, target, book)
        result = compare_images(folder, batch, gold, band, book, target)
        if arm == "substitute-copy":
            result["recovered"] = applied and result["passed"] and any(
                edit["removed"] != target for edit in result["corrections"])
        else:
            result["recovered"] = applied and arm != "pass-no-copy" and result["passed"]
        up_to = 2 if arm == "omit-command" else lab.HANDOVER
        prehistory_equal = all(a["sensor"] == b["sensor"] and exact(a["net"], b["net"])
                               for a, b in zip(batch[:up_to+1], controls[pair, question][:up_to+1], strict=True))
        results.append(dict(trial=i, arm=arm, pair=pair, question=question, expected=target,
                            applied=applied, prehistory_equal=prehistory_equal,
                            physical_after=[r["sent"][0] for r in batch[up_to:] if r["sent"]], **result))
    counts = Counter(result["arm"] for result in results)
    keys = ("applied", "listed", "passed", "recovered", "prehistory_equal")
    summary = {arm: dict(total=total, **{key: sum(row[key] for row in results if row["arm"] == arm)
                                        for key in keys}) for arm, total in counts.items()}
    journal.store(folder / "audit.json", dict(summary=summary, results=results))
    print(summary, flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("origin", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--guest", type=Path)
    cli.add_argument("--index", type=int, choices=(0, 1), default=0)
    cli.add_argument("--stage", choices=("repair", "evidence"), default="repair")
    cli.add_argument("--transfer-anchor", type=Path)
    args = cli.parse_args()
    origin, folder = args.origin.resolve(), args.output.resolve()
    transfer = args.transfer_anchor.resolve() if args.transfer_anchor else None
    if (args.stage == "evidence") != (transfer is not None):
        cli.error("the evidence stage requires its audited transfer anchor")
    if args.guest:
        run(origin, args.guest.resolve(), folder, args.index, args.stage, transfer)
    audit(origin, folder, transfer)
