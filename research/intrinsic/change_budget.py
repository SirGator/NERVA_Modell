"""H112. Fixed gains across all terminal images. Never starts a guest or model.

python3 -B -m intrinsic.change_budget ARCHIVE_PARENT PRIVATE_OUTPUT.json
The score concerns ideal counts, with no simulation or feedback to NERVA.
"""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .letter_bound import bounds
from .letter_optics import GRIDS, SECONDS, run as optics, sensor
from .terminal_audit import ATTENUATE, pixels, read

MODES = ("brightness", "change", "both")


def images(base):
    old, new = base/"H105/setup", base/"H108/setup"
    scale = base/"H106/live"
    for source, folder in [(old, scale), (new, base/"H108/classic")]:
        proof = read(folder/"audit.json")
        require(proof["replayed"] and proof["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
                and proof["setup_sha256"] == journal.fingerprint(source/"meta.json"), "setup provenance")
    entries = read(old/"meta.json")["entries"]+read(new/"meta.json")["entries"]
    require([e["index"] for e in entries] == list(range(8)) and
            len({e["before"] for e in entries}) == 1, "task set")

    def frame(folder, image):
        raw = pixels(folder, image).translate(ATTENUATE)
        return np.frombuffer(raw, np.uint8).reshape(800, 1280, 3)

    frames = {"blank": frame(old, entries[0]["before"])}
    for i, e in enumerate(entries):
        frames[f"task{i}"] = frame(old if i < 6 else new, e["image"])
    # All seven sizes must have received these same initial screens.
    require(read(scale/"meta.json")["hashes"]["journal.jsonl"] == journal.fingerprint(scale/"journal.jsonl"),
            "H106 journal")
    counts = Counter()
    with (scale/"journal.jsonl").open() as stream:
        for row in map(json.loads, stream):
            if row["slot"] == 0:
                task = row["task"]
                require(np.array_equal(sensor(scale, row), frames[f"task{task}"]), "H106 screen mismatch")
                counts[row["cells"], task] += 1
    sizes = [100_000, 1_000_000, 5_000_000, 10_000_000, 25_000_000, 50_000_000, 100_000_000]
    require(counts == Counter({(n, t): 1 for n in sizes for t in (2, 3)}), "wrong scale pairs")

    source = optics(base/"H105")
    train = base/"H105/train"
    with (train/"journal.jsonl").open() as stream:
        for i, row in enumerate(map(json.loads, stream)):
            if 192 <= i < 224 and row["slot"] < 6:
                frames[i] = sensor(train, row)
    for i in [192, 208]:
        require(np.array_equal(frames[i], frames[f"task{(i-192)//16}"]), "demo start")
    probes = {}
    for letter, glyph in source["letters"].items():
        i = next(s["observation"] for s in source["samples"] if s["key"] == letter)
        x, y, w, h = glyph["rect"]
        frames[letter] = frames[i].copy()
        frames[letter][y:y+h, x:x+w] = 0
        probes[letter] = (i, letter, i-1, i-1)
    # Construct only the offline counterfactual. Every other pixel is shared.
    frames["swap"] = frames[193].copy()
    frames["swap"][264:283, 381:391] = frames[209][264:283, 381:391]
    require(np.array_equal(frames["l"], frames["p"]) or
            np.array_equal(frames["l"][135:], frames["p"][135:]), "cursor or terminal changed")
    probes["lp"] = (193, "swap", 192, 192)
    for i in range(0, 8, 2):
        a, b = f"task{i}", f"task{i+1}"
        probes[f"pair{i}_cold"] = (a, b, None, None)
        probes[f"pair{i}_appears"] = (a, b, "blank", "blank")
        probes[f"pair{i}_static"] = (a, b, a, b)
    return frames, probes, sizes, source["journal"]


def planes(gray, old):
    """Match the f32 120 Hz encoder before the idealized budget multiplier."""
    delta = np.zeros_like(gray) if old is None else gray-old
    change = np.maximum(np.concatenate((delta, -delta)), np.float32(0))
    return [(v*np.float32(120)).astype(np.float64) for v in (gray, change)]


def score(a, b):
    d = SECONDS*float(np.square(np.sqrt(a)-np.sqrt(b)).sum())
    e = SECONDS*float(np.abs(a-b).sum())
    v = bounds(d, e, 1)
    lower = 1-v["affinity"]/2
    require(.5 <= lower <= v["success_upper"]+1e-12, "inconsistent ideal bounds")
    return dict(lower=lower, upper=v["success_upper"], D=d, E=e, peak=max(float(a.max()), float(b.max())),
                events=[SECONDS*float(x.sum()) for x in (a, b)])


def run(base):
    frames, probes, sizes, journal_sha = images(base)
    output = dict(seconds=SECONDS, journal=journal_sha, sizes=sizes, controls=probes, grids={})
    for n in GRIDS:
        gray = {k: sensory_audit.features(v, n)["gray"] for k, v in frames.items()}

        def values(i, prev):
            return planes(gray[i], gray[prev] if prev is not None else None)

        training = [values(i+j, i+j-1 if j else None) for i in (192, 208) for j in range(6)]
        totals = SECONDS*np.array([[p.sum() for p in pair] for pair in training]).sum(axis=0)
        if n == 16:
            output["reference"] = float(totals[0])
        target = output["reference"]
        data = output["grids"][n] = {}
        for mode, weights in zip(MODES, ([1, 0], [0, 1], [.5, .5]), strict=True):
            for native in (True, False):
                gain = np.sign(weights) if native else target*np.array(weights)/totals
                budget = float(gain @ totals)
                require(native or math.isclose(target, budget), "unequal training budget")
                key = mode+("_native" if native else "")
                results = {}
                data[key] = dict(gain=gain.tolist(), expected=budget, probes=results)

                def scale(pair):
                    return np.concatenate([g*p for g, p in zip(gain, pair, strict=True) if g])

                for name, (a, b, pa, pb) in probes.items():
                    result = score(scale(values(a, pa)), scale(values(b, pb)))
                    if mode == "change" and name.endswith(("_cold", "_static")):
                        require(result["events"] == [0, 0] and result["upper"] == .5, "false transient")
                    results[name] = result
        for name in probes:
            d = [data[mode]["probes"][name]["D"] for mode in MODES]
            require(math.isclose(d[2], (d[0]+d[1])/2, rel_tol=1e-9), "unequal component contribution")
        print(n, target, totals.tolist(), flush=True)
    return output


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve previous result")
    data = run(args.archive.resolve())
    with args.output.open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
