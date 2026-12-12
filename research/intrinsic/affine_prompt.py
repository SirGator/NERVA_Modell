"""Remove only the original instruction ink in sealed, preopened H103 file trials.

This is an external, offline intervention. Stop on the first different decision,
before model outputs and the recorded keyboard history can disagree.
"""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from observatory import journal
from . import class_audit as audit, class_pixels as px, class_scale as c, exposure
from . import hundred_audit as h, hundred_controls as ctrl
from .audit import require


# Measured on the two original 1280x800 Mousepad starts, excluding the caret.
# Right and bottom bounds are exclusive. All model-generated marks must remain.
GLYPHS = {"equal": (457, 2021), "same": (322, 1394)}


def strip(image, reference, task):
    end, count = GLYPHS[task]
    require(image.shape == reference.shape == (800, 1280, 3) and
            image.dtype == reference.dtype == np.uint8, "full RGB frame")
    region = np.s_[88:104, 8:end]
    letters = reference[region]
    mask = np.any(letters != 255, axis=2)
    require(mask.sum() == count and np.array_equal(image[region], letters), "unexpected task pixels")
    blank = image.copy()
    blank[region][mask] = 255
    return blank


def run(root, binary, trial):
    os.umask(0o077)
    index = c.read(root/"meta.json")
    study = c.read(root.parent/"study.json")
    require(index["binary"] == journal.fingerprint(binary) == study["binary"]
            and study["study"] == "H103" and index["protocol"] == "H102" and index["attenuate"],
            "expected H103 with its original transform")
    peak, results = 0, {}
    references = {}
    dims = h.sizes(binary)
    for fork in (f for f in c.BLIND if f.trial == trial):
        folder = root/fork.name
        meta, rows = px.branch(folder, fork, index["protocol"])
        require(journal.fingerprint(folder/"meta.json") == index["run_hashes"][fork.name],
                "changed trial")
        old, echo, prior = audit.parent_state(root, index, fork, meta)
        require(audit.file_setup(root, folder, index, fork, meta, rows), "setup changed before capture")
        reference = px.frame(folder, rows[0]["image"])
        refs = references.setdefault(fork.task, reference)
        with TemporaryDirectory() as work:
            tmp = Path(work)
            audit.sensor_images(folder, rows, tmp, True)
            guard = h.budget(root, fork.cells, dims, peak)
            seq = []
            changed = {}
            prev, ever = prior["core"], prior["ever"]
            with h.process(binary, fork.cells, old, expected_tick=fork.tick) as (info, query):
                for i, row in enumerate(rows):
                    require(echo == row["executed"], "mismatched action history")
                    rgb = strip(px.frame(folder, row["image"]), refs, fork.task)
                    Image.fromarray(rgb).save(tmp/"raw.ppm", format="PPM")
                    exposure.filter_frame(tmp/"raw.ppm", tmp/"probe.ppm")
                    net = query(tmp/"probe.ppm", echo)
                    other = dict(row, net=net, sent=net["keys"], motor=net["motor"])
                    prev, ever = h.check_net(other, fork.tick+4*i, prev, ever)
                    for sub, (a, b) in enumerate(zip(row["net"]["bins"], net["bins"], strict=True)):
                        for k in ("visual", "core", "motor_arrivals", "motor"):
                            if a[k] != b[k]:
                                changed.setdefault(k, 4*i+sub+1)
                    seq.append((net["keys"] or ["-"])[0])
                    echo = net["keys"]
                    if echo != row["sent"]:
                        changed["choice_window"] = i+1
                        break
            peak = max(peak, info["peak"])
            require(peak < guard["reserve"], "memory limit exceeded")
            results[fork.name] = dict(original=ctrl.sequence(r["net"] for r in rows),
                                      masked_through_first_change="".join(seq), first=changed,
                                      peak=info["peak"], start=meta["recorded_state"],
                                      journal=meta["hashes"]["journal.jsonl"])
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("binary", type=Path)
    cli.add_argument("--trial", type=int, required=True, choices=tuple(c.TRIALS))
    args = cli.parse_args()
    ctrl.memory_limit(c.TRIALS[args.trial])
    print(journal.compact(run(args.archive.resolve(), args.binary.resolve(), args.trial)))
