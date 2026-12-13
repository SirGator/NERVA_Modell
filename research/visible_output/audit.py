"""Compare A/D key delivery with the editor line in sensor frames and the camera tail.

Run on completed trials with both lowercase a and d in the combined prompts.
The first input of each trial precedes its first possible neural keystroke.
"""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import subprocess

import numpy as np

from observatory import audit_task, journal, rate_audit


# Debian 13 Xfce, 1280x800. The right edge of the editor starts at x=644.
X, Y, WIDTH, HEIGHT, COLUMNS = 8, 86, 9, 18, 70
VIDEO_TOLERANCE = 5  # maximum mean absolute grayscale error per character cell


@dataclass
class Trial:
    path: Path
    meta: dict
    rows: list
    task: str
    prompt: np.ndarray


def cells(strip):
    return strip.astype(np.int16).reshape(HEIGHT, COLUMNS, WIDTH).transpose(1, 0, 2)


def sensor(path, key):
    desktop = rate_audit.frame(path, key)
    if desktop.size != (1280, 800):
        raise ValueError("unexpected desktop size")
    line = desktop.crop((X, Y, X+COLUMNS*WIDTH, Y+HEIGHT))
    return cells(np.asarray(line.convert("L")))


def alphabet(prompts):
    """Use only the facilitator's input, never a key the network produced."""
    blank = np.full((HEIGHT, WIDTH), 255, dtype=np.int16)
    caret = blank.copy()
    caret[:, 0] = 13
    glyphs = {" ": blank, "|": caret}
    for task, prompt in prompts:
        for letter, cell in zip(task, prompt, strict=True):
            if letter in "ad" and not np.array_equal(glyphs.setdefault(letter, cell), cell):
                raise ValueError("inconsistent Mousepad glyphs in the prompts")
    if not {"a", "d"} <= glyphs.keys():
        raise ValueError("supply trials containing both a and d in their prompts, e.g. an a7/d7 pair")
    for key, glyph in glyphs.items():
        if any(np.abs(glyph-other).mean() <= 2*VIDEO_TOLERANCE
               for label, other in glyphs.items() if label != key):
            raise ValueError("ambiguous glyph templates")
    return glyphs


def decode(line, prompt, glyphs, tolerance=0):
    """Return a contiguous A/D suffix or None for changed or ambiguous pixels."""
    if np.any(np.abs(line[:len(prompt)]-prompt).mean(axis=(1, 2)) > tolerance):
        return None
    suffix = line[len(prompt):]
    labels = np.full(len(suffix), "?")
    for letter, cell in glyphs.items():
        labels[np.abs(suffix-cell).mean(axis=(1, 2)) <= tolerance] = letter
    match = re.fullmatch(r"([ad]*)\|? +", "".join(labels))
    return match[1] if match else None


def tail_indices(clock, start, last_event):
    """Clock rows describe real captures. Repeats occur before that row's frame."""
    previous, captured = -1, start-1
    tail = []
    for row in clock:
        repeats = row["repeated"]
        if (row["start"] != start or type(row["captured"]) is not int or row["captured"] <= captured
                or type(row["frame"]) is not int
                or type(repeats) is not int or repeats < 0 or (previous == -1 and repeats)
                or row["frame"] != previous + repeats + 1):
            raise ValueError("inconsistent camera clock")
        previous, captured = row["frame"], row["captured"]
        if captured > last_event:
            tail.append(previous)
    return tail[-2:]


def camera(path, indices):
    """Select by decoded frame number, independent of the MP4 start timestamp."""
    first, last = indices
    # Keep an unexpected third frame to detect a clock ending before the film.
    select = f"select='eq(n,{first})+gte(n,{last})',crop={COLUMNS*WIDTH}:{HEIGHT}:{X}:{Y},format=gray"
    data = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1", "-filter_threads", "1",
        "-i", str(path/"guest.mp4"), "-vf", select, "-fps_mode", "passthrough",
        "-frames:v", "3", "-threads", "1", "-f", "rawvideo", "-"])
    if len(data) != 2*HEIGHT*COLUMNS*WIDTH:
        raise ValueError("camera frame count differs from clock")
    return [cells(strip) for strip in np.frombuffer(data, np.uint8).reshape(2, -1)]


def prepare(path):
    meta = journal.validated(path)
    if (meta["mode"] != "tap" or meta["config"]["keyboard"] != "ad"
            or not meta.get("document", {}).get("preopened") or meta["observations"] != 24):
        raise ValueError("expected a 24-window preopened A/D trial")
    physical = audit_task.audit(path)
    task = physical["task"]
    if len(task)+physical["opportunities"]+2 > COLUMNS:
        raise ValueError("possible output extends past the checked editor line")
    rows = list(journal.entries(path))
    prompt = sensor(path, rows[0]["image"])[:len(task)]
    return Trial(path, meta, rows, task, prompt)


def check(trial, glyphs):
    path, rows, prompt = trial.path, trial.rows, trial.prompt
    text = ""
    mismatches, unreadable = [], []
    last_press = None
    for n, row in enumerate(rows, 1):
        # Compare before appending the current action. 'executed' can be a
        # copy inherited from a different desktop, and 'keys' may be gated.
        visible = decode(sensor(path, row["image"]), prompt, glyphs)
        if visible is None:
            unreadable.append(n)
        elif visible != text:
            mismatches.append(n)
        if row["sent"]:
            if row["sent"] not in (["a"], ["d"]):
                raise ValueError("expected at most one A/D key per decision")
            text += row["sent"][0]
            last_press = n

    actions = (path/"actions.jsonl").read_text().splitlines()
    last_event = max(json.loads(actions[-1])["t"], rows[-1]["decided"])
    clock_file = path/"clock.jsonl"
    clock = map(json.loads, clock_file.read_text().splitlines())
    indices = tail_indices(clock, trial.meta["clock"], last_event)
    result = dict(folder=path.name, journal=trial.meta["journal_sha256"], presses=len(text),
                  clock_sha256=journal.fingerprint(clock_file), video_sha256=None,
                  last_press_window=last_press, input_mismatches=mismatches,
                  unreadable_inputs=unreadable, final_frames=indices,
                  visible_length=None, matches_sent=None, status="insufficient_captures")
    if len(indices) == 2:
        a, b = [decode(frame, prompt, glyphs, VIDEO_TOLERANCE) for frame in camera(path, indices)]
        result["video_sha256"] = journal.fingerprint(path/"guest.mp4")
        if a is None or b is None:
            result["status"] = "unreadable"
        elif a != b:
            result["status"] = "unstable"
        else:
            result.update(visible_length=len(a), matches_sent=a == text,
                          status="match" if a == text else "mismatch")
    return result


def audit(folders):
    paths = [Path(p).resolve() for p in folders]
    if not paths or len(paths) != len(set(paths)):
        raise ValueError("expected distinct trial folders")
    trials = [prepare(p) for p in paths]
    glyphs = alphabet((t.task, t.prompt) for t in trials)
    return [check(t, glyphs) for t in trials]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    print(json.dumps(audit(parser.parse_args().folders), indent=2))
