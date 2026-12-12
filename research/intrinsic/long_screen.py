"""H108 post hoc. Separate the task word from changes after an unintended w.

A laboratory replay of the untrained second wiring, stopping at or before
the two original keyboard paths separate. No connection to the guest.
"""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .long_audit import checked_lines, N, setup
from .terminal_audit import pixels, read


def compare(root):
    folder = root/"tests"
    study = read(root/"study.json")
    meta = read(folder/"meta.json")
    audit = read(folder/"audit-quick.json")
    require(audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json") and
            meta["study"] == journal.fingerprint(root/"study.json"), "changed study")
    for path in ("start.nvm", "hold"):
        require(journal.fingerprint(root/path) == study["artifacts"][path], "start or engine")
    pair = audit["arms"]["initial"]["pairs"][2]
    require(pair["first_choice"] == 3 and pair["sensor_outside_word"] == [0, 0, 151, 151],
            "different confound")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"],
                         lambda i: 80 <= i <= 83 or 88 <= i <= 91)
    _, _, mask, _ = setup(root)
    require(mask.sum() == 2032, "wrong task word")
    inputs = []
    for i, row in enumerate(rows):
        side, slot = divmod(i, 4)
        require((row["arm"], row["task"], row["slot"], row["executed"]) ==
                ("initial", 6+side, slot, ([], ["w"], ["ret"], ["z"])[slot]), "action history")
        inputs.append(np.frombuffer(pixels(folder, row["sensor"]), np.uint8).reshape(800, 1280, 3))
    require(rows[3]["sent"] != rows[7]["sent"], "common history expected only to slot 3")
    result = []
    dims = sizes(root/"hold")
    peak = 0
    with TemporaryDirectory() as work:
        path = Path(work)/"input.ppm"
        for word, rest in ((0, 0), (1, 1), (0, 1), (1, 0)):
            guard = budget(root, N, dims, peak)
            trace = []
            with process(root/"hold", N, root/"start.nvm", expected_tick=48) as (info, query):
                for i in range(4):
                    frame = np.where(mask[:, :, None], inputs[4*word+i], inputs[4*rest+i])
                    Image.fromarray(frame).save(path)
                    out = query(path, rows[i]["executed"])
                    equal = [exact(out, rows[4*t+i]["net"]) for t in (0, 1)]
                    if word == rest:
                        require(equal[word], "original failed")
                    trace.append(dict(sent=out["keys"], same_network=equal))
                    if out["keys"] != rows[i]["sent"] and out["keys"] != rows[4+i]["sent"]:
                        break
            require(info["peak"] < guard["reserve"], "unexpected memory")
            peak = max(peak, info["peak"])
            result.append(dict(word=6+word, rest=6+rest, trace=trace))
    return dict(manifest=audit["manifest_sha256"], comparisons=result, peak=peak)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve previous result")
    journal.store(args.output, compare(args.archive.resolve()))
