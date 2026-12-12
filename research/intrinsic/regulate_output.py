"""H127. Cross the observed data rows and the rest of the two sensor frames offline."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from .audit import require
from .hundred import process, sizes
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .long_audit import checked_lines
from .regulate_scale_audit import build
from .scale_audit import reserve
from .terminal_audit import pixels, PORTS, read

N = 5_000_000
BAND = slice(302, 378)


def compare(a, b):
    fields = ("visual", "visual_arrivals", "core", "signature", "motor_arrivals", "motor", "current")
    return dict(first={k: next((i for i, (x, y) in enumerate(zip(a["bins"], b["bins"], strict=True), 1)
                                if x[k] != y[k]), None) for k in fields},
                changed_key=a["keys"] != b["keys"])


def measure(net):
    bins = net["bins"]
    scores = []
    for k, key in enumerate(PORTS):
        hits = [t for t, b in enumerate(bins, 1) if b["motor"][k]]
        score = [len(hits), -hits[0] if hits else -33, sum(b["motor_arrivals"][k] for b in bins)]
        require(score[0] == net["motor"][k], "motor sum")
        scores.append((score, key))
    scores.sort(reverse=True)
    best = [scores[0][1]] if scores[0][0][0] and scores[0][0] != scores[1][0] else []
    require(best == net["keys"], "motor rank")
    return dict(key=best, spikes=sum(net["motor"]), visual=sum(b["visual"] for b in bins), rank=scores)


def run(root, dest):
    study = build(root)
    folder, binary = root/"live", root/"ports"
    meta, audit = read(folder/"meta.json"), read(folder/"audit.json")
    require(audit["replayed"] and audit["state_hashes_checked"] and audit["protocol"] == "H126" and
            audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json") and
            meta["study"] == journal.fingerprint(root/"study.json"), "H126 full replay")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])[16:20]
    trial = meta["runs"][4]
    parent = root.parent/trial["old"]
    require((trial["trial"], trial["cells"], trial["first"], trial["tick"]) == (4, N, 16, 48)
            and journal.fingerprint(parent) == trial["before"] and
            journal.fingerprint(root/trial["save"]) == trial["after"] and
            all(r["trial"] == 4 and r["task"] == 2 and r["role"] == "own" for r in rows) and
            [r["sent"] for r in rows] == [["ret"], ["w"], ["ret"], ["i"]]
            and rows[-1]["executed"] == ["ret"] and rows[-2]["after"] == rows[-1]["image"], "case identity")
    pre, post = (np.frombuffer(pixels(folder, r["sensor"]), np.uint8).reshape((800, 1280, 3)) for r in rows[2:])
    diff = (post != pre).any(axis=2)
    require(diff[BAND].sum() == 7526 and diff.sum() == 8787 and not diff[:283].any() and
            not diff[397:].any() and not diff[:, :232].any() and not diff[:, 1020:].any(), "unexpected pixels")
    dims, peak = sizes(binary), 0
    nets, trials = {}, {}
    with TemporaryDirectory(dir=dest) as work:
        tmp = Path(work)
        cut, frame = tmp/"cut", tmp/"sensor.ppm"
        cap = reserve(dest, N, dims, peak)
        with process(binary, N, parent, cut, expected_tick=48) as (info, query):
            for r in rows[:3]:
                journal.restore_frame(folder, r["sensor"], frame)
                require(exact(query(frame, r["executed"]), r["net"]), "shared prefix")
        require(info["peak"] < cap, "prefix memory")
        start = journal.fingerprint(cut)
        peak = info["peak"]
        for a, b in ((1, 1), (0, 1), (1, 0), (0, 0)):
            mode = f"{a}{b}"
            raw = (post if b else pre).copy()
            raw[BAND] = (post if a else pre)[BAND]
            frame.write_bytes(b"P6\n1280 800\n255\n"+raw.tobytes())
            endpoint = tmp/mode
            require(journal.fingerprint(cut) == start, "branch origin")
            cap = reserve(dest, N, dims, peak)
            with process(binary, N, cut, endpoint, expected_tick=144) as (info, query):
                net = query(frame, rows[3]["executed"])
            require(info["peak"] < cap and len(net["bins"]) == 32, "branch memory or length")
            peak = max(peak, info["peak"])
            final = journal.fingerprint(endpoint)
            if a == b == 1:
                require(exact(net, rows[3]["net"]) and final == trial["after"], "original endpoint")
            nets[mode] = net
            trials[mode] = dict(input=journal.fingerprint(frame), state=final, **measure(net))
            print(mode, trials[mode]["key"], trials[mode]["spikes"], trials[mode]["rank"][:2], flush=True)
            endpoint.unlink()
    comparisons = {a+"-"+b: compare(nets[a], nets[b]) for a, b in
                   (("11", "01"), ("10", "00"), ("11", "10"), ("01", "00"), ("11", "00"))}
    print(comparisons, flush=True)
    return dict(protocol="H127", plan=journal.fingerprint(Path(__file__).with_name("H127.md")),
                source=journal.fingerprint(Path(__file__)), manifest=audit["manifest_sha256"],
                start=start, end=trial["after"], trials=trials, comparisons=comparisons, peak=peak)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("dest", type=Path)
    args = cli.parse_args()
    root, dest = args.archive.resolve(), args.dest.resolve()
    require(not dest.is_relative_to(root) and not dest.exists(), "new private output")
    memory_limit(100_000_000)
    dest.mkdir()
    journal.store(dest/"summary.json", run(root, dest))
