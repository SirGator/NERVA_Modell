"""H151. Counterfactual sensor prefixes with RGB triples sorted inside each brightness tile."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal, sensory_audit
from .audit import require
from . import context_build as build, context_origin, terminal_audit as k
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .letter_optics import sensor

BAND = slice(80,135)


def sort_band(frame):
    require(frame.shape == (800,1280,3) and frame.dtype == np.uint8, "sensor format")
    out = frame.copy()
    for r in range(64):
        top = max(BAND.start,r*800//64)
        bottom = min(BAND.stop,(r+1)*800//64)
        if top >= bottom:
            continue
        for col in range(0,1280,20):
            tile = out[top:bottom,col:col+20]
            pixels = tile.reshape(-1,3)
            order = np.lexsort(pixels.T[::-1])
            tile[:] = pixels[order].reshape(tile.shape)
            require(np.array_equal(tile.reshape(-1,3)[np.argsort(order)],
                    frame[top:bottom,col:col+20].reshape(-1,3)), "pixel permutation")
    return out


def optical(before,after):
    a,b = [sensory_audit.features(rgb,64)["gray"] for rgb in (before,after)]
    u,v = [(x*np.float32(255)).astype(np.int64) for x in (a,b)]
    return dict(pixels=int(np.count_nonzero(np.any(before!=after,axis=2))),
                float_cells=int(np.count_nonzero(a!=b)),largest=float(np.max(np.abs(a-b))),
                quantized=int(np.count_nonzero(u!=v)))


def trial(root,tmp,binary,dims,run,images,expected,ordered,peak):
    path = tmp/"screen.ppm"
    start = root/run["old"]
    require(journal.fingerprint(start) == run["before"] and run["tick"] == 27696 and
            len(images)==3 and all(not row["executed"] for row in expected), "initial state")
    guard = budget(tmp,k.N,dims,peak)
    rows = []
    with process(binary,k.N,start,None,expected_tick=run["tick"]) as (info,query):
        for frame in images:
            path.write_bytes(b"P6\n1280 800\n255\n"+frame.tobytes())
            rows.append(query(path,[]))
    require(info["peak"] < guard["reserve"], "resources")
    if not ordered:
        require(all(exact(r,t["net"]) for r,t in zip(rows,expected,strict=True)), "original replay")
    return dict(peak=info["peak"],images=[sha256(i.tobytes()).hexdigest() for i in images],
                choices=[r["keys"] for r in rows],reference=expected[-1]["net"]["keys"],
                current_equal=[r["dendritic"]["current"] == t["net"]["dendritic"]["current"]
                               for r,t in zip(rows,expected,strict=True)],
                excitation_equal=[r["dendritic"]["excitation"] == t["net"]["dendritic"]["excitation"]
                                  for r,t in zip(rows,expected,strict=True)],
                local_equal=[r["local"] == t["net"]["local"] for r,t in zip(rows,expected,strict=True)],
                motors=[r["motor"] for r in rows],currents=[r["dendritic"] for r in rows])


def run(root,tmp):
    study = build.verify(root)
    meta,rows = context_origin.archive(root,"tests")
    trials = {}
    for entry in meta["runs"]:
        i = entry["first"]
        row = rows[i]
        if not entry["arm"].startswith("matched-") or row["cue"] not in (["w"],["x"]):
            continue
        t = row["task"]
        trials[entry["arm"],row["cue"][0],t] = entry,rows[i:i+3]
    require(len(trials)==24, "coverage")
    binary = root/"hold"
    dims,peak = sizes(binary),0
    reports = []
    for (arm,letter,task),(entry,own) in trials.items():
        other,opposite = trials[arm,letter,task^1]
        require(entry["before"] == other["before"], "different parents")
        report = dict(arm=arm,letter=letter,task=task,trial=own[0]["trial"])
        original = [sensor(root/"tests",r) for r in own]
        alt = [sensor(root/"tests",r) for r in opposite]
        for x,y in zip(original,alt,strict=True):
            require(np.array_equal(x[:80],y[:80]) and np.array_equal(x[135:],y[135:])
                    and not np.array_equal(x[BAND],y[BAND]), "unmatched images")
        for label,frames,base in (("normal",original,own),("sorted",original,own),("other",alt,opposite)):
            images = frames if label=="normal" else [sort_band(f) for f in frames]
            require(np.array_equal(images[0],images[2]) and np.array_equal(images[0].astype(int)-images[1],
                    original[0].astype(int)-original[1]), "changed letter")
            outcome = trial(root,tmp,binary,dims,entry,images,base,label!="normal",peak)
            peak = max(peak,outcome["peak"])
            if label == "sorted":
                outcome["comparison"] = [optical(x,y) for x,y in zip(original,images,strict=True)]
            report[label] = outcome
        reports.append(report)
        print(arm,letter,task,*[report[mode]["choices"][-1] for mode in ("normal","sorted","other")],flush=True)
    return dict(protocol="H151",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H151.md")),
                manifest=journal.fingerprint(root/"tests/meta.json"),model=study["artifacts"]["hold"],
                peak=peak,trials=reports)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not output.exists() and not output.is_relative_to(root), "private output")
    memory_limit(100_000_000)
    with TemporaryDirectory(dir=output.parent) as tmp:
        journal.store(output,run(root,Path(tmp)))
