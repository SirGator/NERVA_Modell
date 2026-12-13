"""Single-reply E8 controls. Each intervention forks the recorded state exactly once."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from echo import lesson, lesson_audit, lesson_score
from echo.audit import require
from observatory import journal, rate_audit


MODES = ("blank", "erase", "mirror")


def controls(blank, rgb, length, origin, grid):
    """Keep the original prompt, cursor and line breaks in erase and mirror."""
    x, y = origin
    w, h, columns = (grid[k] for k in ("width", "height", "columns"))
    require(rgb.shape == blank.shape and 0 < length <= 26 and columns == rgb.shape[1]//w,
            "unexpected terminal layout")
    cursor = blank[y:y+h, x:x+w]
    space = blank[y:y+h, x+w:x+2*w]
    require(space.shape == (h, w, 3) and np.all(space == space[0, 0]), "invalid blank cell")
    erased, flipped = rgb.copy(), rgb.copy()
    line, col = 0, x//w
    while length:
        count = min(columns-col, length)
        require(count > 0, "missing text cells")
        left, top = x%w+col*w, y+line*h
        rect = np.s_[top:top+h, left:left+count*w]
        erased[rect] = space[0, 0]
        flipped[rect] = rgb[rect][:, ::-1]
        length -= count
        line, col = line+(col+count)//columns, (col+count)%columns
    # Removing the glyphs should leave exactly the blank desktop with a moved cursor.
    expected = blank.copy()
    expected[y:y+h, x:x+w] = space
    left, top = x%w+col*w, y+line*h
    expected[top:top+h, left:left+w] = cursor
    require(np.array_equal(erased, expected) and not np.array_equal(erased, rgb),
            "reply does not match the calibrated cursor and text cells")
    return {"erase": erased, "mirror": flipped}


def marker(row):
    i = row["i"]
    require(row["phase"] == "lesson" and row["reply_to"] == i-1 and row["before"] != row["after"]
            and row["input_start"] < row["input_end"] <= row["seen"] <= row["decided"],
            "unmatched or mistimed E8 reply")
    return dict(arm=row["arm"], reply_to=row["reply_to"], journal_index=i, display_window=i+1,
                frame_t=row["input_end"], field="after", demonstration=row["example"] is not None)


def step(recording, state, row, after, dest):
    fields = [row["before"], after, row["stimulus"], row["demonstration"]]
    with lesson.process(recording.binary, state, "lesson", dest) as (decide, observe, _):
        # Replay.step supplies the real calibrated image for the newly selected key.
        return recording.step(decide, observe, fields)


def compare(recording, grid):
    def frame(key):
        return np.asarray(rate_audit.frame(recording.folder, key))

    blank = frame(recording.meta["blank"])
    y, x = np.where(np.any(frame(recording.templates["a"]) != blank, axis=2))
    origin = int(x.min()), int(y.min())
    events = []
    for unit in recording.meta["units"]:
        start = unit["start"]
        rows = recording.rows[start:start+unit["count"]]
        if not any(r["feedback"] for r in rows):
            continue
        state = recording.path(unit["parent"])
        for row in rows:
            target = recording.work/f"original-{row['i']}.nvm"
            sent, net = step(recording, state, row, row["after"], target)
            require(net == row["net"] and sent == row["sent"], "E8 original diverged")
            if row["feedback"]:
                event = dict(marker(row), original_key=sent, original_drive=net["drive"])
                rgb = frame(row["after"])
                images = controls(blank, rgb, len(row["feedback"]["text"]), origin, grid)
                for mode in MODES:
                    after = row["before"]
                    if mode != "blank":
                        path = recording.work/"input.ppm"
                        path.write_bytes(b"P6\n1280 800\n255\n"+images[mode].tobytes())
                        recording.files["control"] = path
                        after = "control"
                    scratch = recording.work/"branch.nvm"
                    key, altered = step(recording, state, row, after, scratch)
                    scratch.unlink()
                    require(net["start"] == altered["start"] and net["end"] == altered["end"]
                            and net["views"][1:] == altered["views"][1:], "cue or example changed")
                    event[mode] = dict(drive=altered["drive"] != net["drive"], choice=key != sent,
                                       key=key, values=altered["drive"])
                event["cursor_choice"] = event["blank"]["key"] != event["erase"]["key"]
                events.append(event)
            state = target
        require(journal.fingerprint(state) == recording.meta["checkpoints"][unit["child"]],
                "original E8 checkpoint differs")
    return events


def audit(folder, binary):
    proof = lesson_audit.audit(folder, binary)
    with TemporaryDirectory() as work:
        recording = lesson_score.Replay(binary, folder, Path(work))
        require(proof["journal"] == recording.meta["hashes"]["journal.jsonl"], "journal changed")
        events = compare(recording, proof["pixels"]["grid"])
    require(len(events) == proof["pixels"]["changed"]["teacher"] and
            journal.fingerprint(binary) == proof["binary"], "reply count or observer changed")
    summary = {mode: {k: sum(e[mode][k] for e in events) for k in ("drive", "choice")}
               for mode in MODES}
    return dict(name=folder.name, mislead=proof["mislead"], layout=proof["layout"], seed=proof["seed"],
                binary=proof["binary"], journal=proof["journal"], summary=summary,
                cursor_choices=sum(e["cursor_choice"] for e in events), events=events)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    reports = [audit(p.resolve(), args.binary.resolve()) for p in args.folders]
    require(len({(r["mislead"], r["seed"]) for r in reports}) == len(reports), "duplicate E8 run")
    print(json.dumps(reports, indent=2, allow_nan=False))
