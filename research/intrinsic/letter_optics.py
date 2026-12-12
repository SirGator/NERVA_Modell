"""H109. Optical contrast of externally demonstrated H105 letters.

python3 -B -m intrinsic.letter_optics H105 OUTPUT.json
Only sensor arrays and rate sums are computed. No spike sampling, replay,
model invocation or guest interaction. All journal indices start at zero.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path

import numpy as np

from observatory import journal, sensory_audit
from . import terminal_audit as audit
from .audit import require

GRIDS = (16, 32, 64, 128)
SECONDS = .32


def sensor(folder, row):
    data = audit.pixels(folder, row["sensor"])
    require(data == audit.pixels(folder, row["image"]).translate(audit.ATTENUATE),
            "unexpected attenuation")
    return np.frombuffer(data, np.uint8).reshape(800, 1280, 3)


def rates(frame, n):
    """Same raster-order f32 accumulation, integer bounds and 120 Hz as H105."""
    gray = sensory_audit.features(frame, n)["gray"]
    return (gray*np.float32(120)).astype(np.float64)


def reference(frame):
    sums = {n: float(rates(frame, n).sum()) for n in GRIDS}
    return {n: dict(events=SECONDS*sums[n], scale=sums[16]/sums[n]) for n in GRIDS}


def measure(frame, slot, refs):
    x = 381+10*(slot-1)
    rect = np.s_[264:283, x:x+10]
    cell = frame[rect]
    ink = int(np.count_nonzero(cell.any(axis=2)))
    require(0 < ink < 190 and frame[264:283, x+10:x+20].any(axis=2).all(),
            "expected visible ink and adjacent cursor")
    masked = frame.copy()
    masked[rect] = 0
    require(np.count_nonzero(np.any(masked != frame, axis=2)) == ink, "mask outside cell")
    # Exact area control. Removing nonnegative ink never cancels across tiles.
    # Pixel fragments at tile boundaries contribute in proportion to overlap.
    numerator = int((cell.astype(np.int64) @ np.array([2126, 7152, 722])).sum())
    equal = SECONDS*120*numerator/(4000*255*10000)
    result = {}
    for n in GRIDS:
        original, blank = rates(frame, n), rates(masked, n)
        delta = original-blank
        indices = np.flatnonzero(delta)
        require(len(indices) and delta.min() >= 0, "missing or negative optical signal")

        def metrics(scale):
            return dict(sum_delta_hz=float(delta.sum()*scale), peak_delta_hz=float(delta.max()*scale),
                        peak_hz=float(original.max()*scale), peak_affected_hz=float(original[indices].max()*scale),
                        events=SECONDS*float(original.sum()*scale), difference=SECONDS*float(delta.sum()*scale))

        scale = refs[n]["scale"]
        result[n] = dict(channels=indices.tolist(), delta_hz=delta[indices].tolist(),
                         native=metrics(1.), budget=metrics(scale), equal_area_native=equal*(n/16)**2,
                         equal_area_budget=equal)
    return dict(rect=[x, 264, 10, 19], ink=ink, grids=result)


def run(root):
    folder = root/"train"
    meta = audit.read(folder/"meta.json")
    verification = audit.read(folder/"audit.json")
    log = folder/"journal.jsonl"
    require(meta.get("completed") and meta["protocol"] == "H105" and meta["role"] == "train"
            and verification["replayed"] and verification["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
            and journal.fingerprint(log) == meta["hashes"]["journal.jsonl"], "unaudited training")
    fields = ("i", "arm", "trial", "episode", "slot", "role", "task", "external", "sent", "image", "after", "sensor")
    with log.open() as stream:
        rows = [{k: row[k] for k in fields} for row in map(json.loads, stream)]
    require(len(rows) == 576 and [r["i"] for r in rows] == list(range(576)), "window order")
    first = rows[192]
    require((first["arm"], first["episode"], first["task"], first["slot"], first["external"])
            == ("watch", 0, 0, 0, ["l"]), "wrong optical reference")
    refs = reference(sensor(folder, first))
    samples, conditions = [], {}
    for row in rows:
        if not row["external"] or row["external"] == ["ret"]:
            continue
        key, = row["external"]
        nxt = rows[row["i"]+1]
        slot = nxt["slot"]
        require(row["arm"] in ("watch", "fixed") and row["role"] == nxt["role"] == "observe"
                and not row["sent"] and all(row[k] == nxt[k] for k in ("trial", "arm", "episode", "task"))
                and slot == row["slot"]+1 and key == audit.COMMANDS[row["task"]][slot-1]
                and row["after"] == nxt["image"], "not the first observed frame of a demonstration")
        # Retain every exposure. The same verified image at the same slot
        # necessarily has the same optical contrast, so compute this once.
        identity = (nxt["sensor"], nxt["image"], slot)
        if key not in conditions:
            conditions[key] = dict(identity=identity, **measure(sensor(folder, nxt), slot, refs))
        require(conditions[key]["identity"] == identity, "new image requires separate contrast")
        samples.append(dict(arm=row["arm"], episode=row["episode"], key=key,
                            action=row["i"], observation=nxt["i"]))
    require(Counter((s["arm"], s["key"]) for s in samples)
            == Counter({(a, k): 6 for a in ("watch", "fixed") for k in "lspwd"}), "incomplete sample")
    return dict(seconds=SECONDS, journal=meta["hashes"]["journal.jsonl"], reference=first["sensor"],
                grids=refs, samples=samples, letters=conditions)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    os.umask(0o077)
    require(not args.output.resolve().is_relative_to(args.archive.resolve()), "preserve archive")
    report = run(args.archive)
    with args.output.open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
