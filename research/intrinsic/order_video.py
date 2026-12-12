"""H156. Verify the setup film, including the late blank image of desktop 21."""
import argparse
from pathlib import Path
import subprocess

import numpy as np
from observatory import journal
from .audit import require
from . import order_setup, context_prepare, terminal_audit as k
from .cue_prepare import luma
from .order_bands import BANDS

ORIGINAL = "4e2f2665d77d98e811f184e689ffc0053cbd5a3ef280da28ea2665ac5070415e"


def review_packet(folder,meta,observed,expected):
    """Bound the five outliers in a single held packet by the measured glyph gap."""
    glyphs = {}
    for entry in meta["entries"]:
        spaces,zoom = order_setup.desk.settings(entry["index"])
        if zoom:
            continue
        band = luma(k.pixels(folder,entry["image"])[k.BAND]).reshape(55,1280)
        for j,ch in enumerate((" "*spaces+entry["task"]).ljust(58)):
            patch = band[:,3+22*j:3+22*(j+1)]
            glyphs[ch,patch.tobytes()] = patch
    gap = min(int(np.abs(a-b).max()) for (x,_),a in glyphs.items()
              for (y,_),b in glyphs.items() if x!=y)
    error = np.abs(observed-expected)
    outliers = [(int(i%1280),int(i//1280)+80,int(observed[i]),int(expected[i]))
                for i in np.flatnonzero(error>24)]
    require(outliers==[(493,103,190,230),(493,107,197,232),(397,108,189,229),
                       (493,108,193,232),(397,110,207,232)] and 2*int(error.max())<gap,
            "unverified compression change")
    return dict(frame=21598,max_error=int(error.max()),distinct_character_gap=gap,
                xy_observed_expected=[list(v) for v in outliers])


def video(folder, meta, camera):
    recorded = journal.fingerprint(folder/"meta.json")==ORIGINAL
    clock = k.h.lines(folder/"clock.jsonl")
    final = clock[-1]["captured"]
    last = meta["entries"][-1]["stored"]
    require(last < meta["clock"]+camera["frames"]*100_000 and last < final+100_000,
            "snapshot outside last video frame")

    def frame(t):
        sample = next(c for c in reversed(clock) if c["captured"] <= t)
        require(t-sample["captured"] < 200_000, "no nearby recorded frame")
        return sample["frame"]

    expected, intervals = {}, []
    for entry in meta["entries"]:
        # Only the blank editor of entry 21. The original sensor frame,
        # recorded before typing, is checked separately by documents().
        if recorded and entry["index"]==21:
            first = next(c for c in clock if c["captured"]>=entry["start"])
            lag = first["captured"]-entry["start"]
            require(first["frame"]==2380 and 0<=lag<200_000,"unreviewed blank frame")
            blank = first["frame"]
            camera["blank_after_start"] = dict(index=21,frame=blank,lag_us=lag)
        else:
            blank = frame(entry["start"])
        ready = frame(entry["end"])
        # Some savevm calls freeze the camera. Include every held packet,
        # stopping before a newer capture can show the next desktop.
        stop = min((entry["stored"]-meta["clock"])//100_000 + 1,
                   next((c["frame"] for c in clock if c["captured"] > entry["stored"]), camera["frames"]))
        require(blank < ready < stop, "task not visible in film")
        intervals.append(dict(index=entry["index"], blank=blank, first=ready, last=stop-1))
        for key, frames in (("before", [blank]), ("image", range(ready, stop))):
            band = k.pixels(folder, entry[key])[k.BAND]
            y = luma(band)
            for i in frames:
                require(i not in expected, "overlapping assignments")
                expected[i] = y

    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-xerror", "-threads", "2",
           "-i", folder/"guest.mp4", "-filter_threads", "1", "-vf",
           "crop=1280:55:0:80:exact=1,extractplanes=y", "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    worst = 0
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for i in range(camera["frames"]):
            raw = proc.stdout.read(55*1280)
            require(len(raw) == 55*1280, "missing video frame")
            if i in expected:
                observed = np.frombuffer(raw, np.uint8)
                error = int(np.abs(observed-expected[i]).max())
                if recorded and i==21598 and error>24:
                    camera["posthoc_held"] = review_packet(folder,meta,observed,expected[i])
                else:
                    worst = max(worst,error)
        require(not proc.stdout.read(1) and not proc.wait(), "video decode failed")
    require(worst <= 24, "movie differs from the verified task display")
    camera.update(ack_after_last_capture_us=last-final, displays=intervals,
                  compared_frames=len(expected), max_regular_luma_error=worst)


def setup(root):
    iso,bands,_,_ = context_prepare.setup(root.parent/"H149")
    meta,new = order_setup.documents(root)
    record = order_setup.sealed(root)
    require(meta["iso"]==iso and len(bands)==20 and record["receipt"]["bands"]==BANDS,
            "not the inspected setup")
    bands.extend(new)
    require(len(set(bands))==30,"repeated prompt")
    folder = root/"setup"
    camera = k.camera(folder,meta["clock"],meta["entries"][0]["start"],meta["entries"][-1]["end"])
    video(folder,meta,camera)
    return iso,bands,{},camera


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    print(setup(cli.parse_args().archive.resolve())[3],flush=True)
