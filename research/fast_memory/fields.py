"""One-line terminal control based on displacement measured during motor calibration."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import subprocess

import numpy as np

from echo.audit import require
from observatory import journal, rate_audit
from . import visual

FEATURES = ("fields", "bias", "pairs")


def image(folder, key):
    return np.asarray(rate_audit.frame(folder, key), dtype=np.int16)


def geometry(blank, responses):
    """Measure the displacement of a uniform block after a single motor spike."""
    boxes = set()
    for after in responses:
        y, x = np.where(np.any(after != blank, axis=2))
        require(len(y) > 0, "missing displacement")
        x0, x1, y0, y1 = int(x.min()), int(x.max()+1), int(y.min()), int(y.max()+1)
        w = (x1-x0)//2
        require(w > 0 and x1-x0 == 2*w, "invalid displacement")
        marker = blank[y0:y1, x0:x0+w]
        require(np.all(marker == marker[0, 0]) and np.array_equal(marker, after[y0:y1, x0+w:x1]),
                "missing repeated uniform marker")
        boxes.add((x0, y0, w, y1-y0))
    require(len(boxes) == 1, "inconsistent calibration")
    return boxes.pop()


def encode(blank, frame, rect):
    """Any non-uniform signed change in a calibrated field evokes one spike."""
    x, y, w, h = rect
    size = (blank.shape[1]-x)//w
    diff = frame-blank
    strip = diff[y:y+h, x:x+w*size]
    require(np.count_nonzero(diff) == np.count_nonzero(strip), "motion outside calibrated line")
    cells = strip.reshape(h, size, w, 3)
    active = np.any(cells != cells[0:1, :, 0:1, :], axis=(0, 2, 3))
    return (np.flatnonzero(active)+1).tolist()


def field_codes(lab, guest, rows):
    old, folder = lab/"08"/guest, lab/"09"/guest
    meta = json.loads((folder/"meta.json").read_text())
    blank = image(folder, meta["blank"])
    rect = geometry(blank, [image(old, key) for key in meta["templates"]])
    codes = {key: encode(blank, image(folder, key), rect) for key in {r["stimulus"] for r in rows}}
    return rect, 1+(blank.shape[1]-rect[0])//rect[2], codes


def prepare(request, rows, features, size, codes, arm):
    def transform(r):
        active = codes[r["stimulus"]]
        return [0]+active if features == "bias" else active or [0]

    training = [r for r in rows if r["phase"] == "lesson" and
                (r["arm"] == arm or (arm.endswith("12") and r["arm"] == arm[0]+"5"))]
    probes = [r for r in rows if r["phase"] == "blind" and r["arm"] == arm]
    for lesson, row in zip(request["lessons"], training, strict=True):
        lesson["cue"] = transform(row)
    request["probes"] = [transform(row) for row in probes]
    request["pair_inputs"] = size if features == "pairs" else 0


def expanded(request):
    """Independent combinatorial reference for the threshold circuit."""
    n = request["pair_inputs"]
    def expand(cue):
        return cue + [i for i, (a, b) in enumerate(combinations(range(n), 2), n) if a in cue and b in cue]
    return dict(request, probes=list(map(expand, request["probes"])),
                lessons=[dict(t, cue=expand(t["cue"])) for t in request["lessons"]])


def evaluate(lab, binary):
    result = dict(binary=journal.fingerprint(binary), guests={})
    for guest in visual.GUESTS:
        rows, table, effects, hashes = visual.recording(lab, guest)
        # E9a stores its journal digest in hashes rather than the observatory manifest.
        rect, size, codes = field_codes(lab, guest, rows)
        records = {}
        for arm in visual.mixed.ARMS:
            records[arm] = {}
            for features in FEATURES:
                trials = {}
                for mode in visual.MODES:
                    request, probes = visual.episode(rows, effects, arm, mode)
                    prepare(request, rows, features, size, codes, arm)
                    reply = json.loads(subprocess.check_output([binary], input=journal.compact(request)+"\n", text=True))
                    error = visual.verify(expanded(request), reply)
                    keys = [None if r["port"] is None else table[r["port"]] for r in reply["probes"]]
                    trials[mode] = dict(scores=visual.scores(probes, keys), error=error, output=reply)
                records[arm][features] = trials
        result["guests"][guest] = dict(hashes=hashes, geometry=rect, fields=size-1, runs=records)
    require(journal.fingerprint(binary) == result["binary"], "binary changed during experiment")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.lab.resolve(), args.binary.resolve()), allow_nan=False, indent=2))
