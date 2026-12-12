"""Offline D01 audit. Never sends events to the guest or the learner."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

from echo.audit import require
from echo.command_audit import check_port, keyboard, select, visual_change
from echo.sequence import pulses
from echo.transfer_audit import archive, camera, FROZEN, WINDOW
from . import instruction, journal
from .file_choice import schedule, verify

TARGETS = {"contents": ["l", "s", "ret"], "location": ["p", "w", "d", "ret"]}


def score(task, presses):
    goal, = [word for word in TARGETS if word in task.split()]
    target = TARGETS[goal]
    return dict(goal=goal, keys=presses, first=presses[:1] == target[:1],
                exact=presses == target, other=presses != target and presses in TARGETS.values())


def actions(events, rows, plan):
    """Match every transition, including key releases and the external boundary."""
    pos = 0

    def event(origin, kind, value, low, high):
        nonlocal pos
        require(pos < len(events), "missing action")
        e = events[pos]
        require((e["origin"], e["type"], e["values"]) == (origin, kind, value) and
                low <= e["t"] <= high and (not pos or events[pos-1]["t"] <= e["t"]),
                f"unexpected device action {pos}")
        pos += 1

    last = 0
    for trial, (_, _, task) in enumerate(plan):
        first = rows[6*trial]
        event("extern", "snapshot", ["sentenceReady"], last, first["input_start"])
        for _ in range(2):
            for transition in (["alt", "tab"], []):
                event("extern", "keys", transition, last, first["input_start"])
        for keys in (["alt", "tab"], *instruction.keypresses(task), ["ctrl", "s"], ["alt", "tab"]):
            for transition in (keys, []):
                event("extern", "keys", transition, first["input_start"], first["input_end"])
        event("extern", "handover", [], first["input_end"], first["decided"])
        for row in rows[6*trial:6*trial+6]:
            if row["sent"] is not None:
                for transition in ([row["sent"]], []):
                    event("neuronal", "keys", transition, row["ready"], row["captured"])
            last = row["sampled"]
    require(pos == len(events), "extra device actions")


def replay(batch, binary, state, images):
    prev = None
    with pulses(binary, state, freeze=True, context=True) as (query, _):
        for r in batch:
            ref = f'row {r["i"]}'
            copy = prev["port"] if prev else None
            check_port(r["copy"], copy, ref+" copied action")
            if prev:
                require((r["input_start"], r["input_end"], r["before"], r["after"]) ==
                        (prev["ready"], prev["captured"], prev["base"], prev["answer"]) and
                        prev["sampled"] <= r["t"], ref+" own feedback")
            else:
                require((r["input_start"], r["input_end"]) == (r["t"], r["seen"]), ref+" first pair")
            times = [r[k] for k in ("input_start", "input_end", "seen", "decided", "ready", "captured", "sampled")]
            require(times == sorted(times) and r["t"] <= r["seen"], ref+" sequencing")
            a, b = images[r["before"]], images[r["after"]]
            response = query(a, b, copy, WINDOW)
            require(response == r["net"], ref+" full replay differs")
            peak = select(response["drive"])
            check_port(response["choice"], peak, ref+" motor maximum")
            check_port(r["port"], peak, ref+" output port")
            require(r["sent"] == (None if peak is None else keyboard(r["layout"])[peak]), ref+" key")
            require(all(response[k] == 0 for k in FROZEN), ref+" unexpected plasticity")
            when = response["start"]+(8000 if copy is not None else 0)
            require(sorted(response["spikes"]) == sorted(
                    [[when, i] for i in response["active"]] +
                    ([] if copy is None else [[response["start"], 1152+copy]])), ref+" spike timing")
            prev = r


def differences(a, b):
    with Image.open(a) as x, Image.open(b) as y:
        return ImageChops.difference(x, y).getbbox()


def evaluate(folder, parent):
    meta, rows = archive(folder, journal.fingerprint(parent/"echo"))
    require(meta["protocol"] == "D01" and meta["frozen"] and not meta["teacher"] and
            meta["preopened"] and meta["span"] == WINDOW, "wrong protocol")
    binary, states = verify(parent, meta["iso"])
    require({str(path.relative_to(parent)): journal.fingerprint(path) for path in states.values()} ==
            meta["states"], "state identity changed")
    plan = schedule()
    require(len(rows) == 6*len(plan) == 96, "incomplete D01")
    for i, row in enumerate(rows):
        require((row["i"], row["trial"], row["slot"], row["phase"]) == (i, i//6, i % 6, "test")
                and (row["layout"], row["condition"], row["task"]) == plan[i//6], "plan mismatch")
    actions([json.loads(s) for s in (folder/"actions.jsonl").read_text().splitlines()], rows, plan)
    film = camera(folder, meta, rows)
    results, pairs = [], []
    with TemporaryDirectory() as tmp:
        images = {}
        for row in rows:
            for field in ("before", "after", "base", "answer"):
                k = row[field]
                if k not in images:
                    path = Path(tmp)/f"{len(images)}.ppm"
                    journal.restore_frame(folder, k, path)
                    with Image.open(path) as image:
                        require(image.size == (1280, 800), "unexpected dimensions")
                    images[k] = path

        for trial, (layout, condition, task) in enumerate(plan):
            batch = rows[6*trial:6*trial+6]
            replay(batch, binary, states[layout, condition], images)
            first = batch[0]
            view = visual_change(images[first["before"]], images[first["after"]])
            require(view["sensors"] == first["net"]["active"], "first receptor mismatch")
            presses = [r["sent"] for r in batch if r["sent"] is not None]
            results.append(dict(trial=trial, layout=layout, condition=condition, task=task,
                                **score(task, presses), **view, before=first["before"], after=first["after"],
                                unchanged_at_choice=first["after"] == first["base"],
                                final=batch[-1]["answer"], active_start=first["sent"] is not None))
        for a in results:
            if a["goal"] != "contents":
                continue
            b, = [r for r in results if (r["layout"], r["condition"], r["task"]) ==
                  (a["layout"], a["condition"], a["task"].replace("contents", "location"))]
            pairs.append(dict(trials=[a["trial"], b["trial"]], same_blank=a["before"] == b["before"],
                              box=differences(images[a["after"]], images[b["after"]]),
                              sensor_delta=len(set(a["sensors"]) ^ set(b["sensors"])),
                              same_first=a["keys"][:1] == b["keys"][:1], same_trace=a["keys"] == b["keys"]))

    return dict(film=film, decisions=len(rows), images=len(images), blanks=len({r["before"] for r in results}),
                instructions=len({r["after"] for r in results}),
                totals={k: sum(r[k] for r in results) for k in ("first", "exact", "other", "active_start")},
                physical=dict(Counter(r["sent"] for r in rows)), pairs=pairs, results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.folder, args.archive), indent=2))
