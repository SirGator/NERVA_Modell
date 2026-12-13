"""H176. Predict the delayed local currents from the calibrated desktop, before motor replay."""
import argparse
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import panel_study as lab, terminal_audit as k
from .learning_lag import coefficient
from .order_replay import memory
from .panel_memory import advance
from .repeat_lesson import image


def predict(root):
    study = k.read(root/"study.json")
    meta = k.read(root/"train/meta.json")
    require(study["study"] == meta["protocol"] == "H176" and meta["completed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and study["setup"] == journal.fingerprint(root/"setup/meta.json"), "lesson receipt")
    setup,_ = lab.setup(root)
    previews = []
    for entry in setup["entries"]:
        if entry["index"] < min(lab.BASES):
            continue
        raw = k.pixels(root/"setup",entry["image"]).translate(k.ATTENUATE)
        grid = np.frombuffer(raw,np.uint8).reshape(800,1280,3).sum(2,dtype=np.int16)
        previews.append(image(grid))
    q = np.stack(previews)
    require(q.shape == (12,4096),"wording coverage")
    currents = {}
    for arm,run in zip(lab.TRAIN,meta["runs"],strict=True):
        path = root/f"train/states/{arm}-0.nvm"
        require(run["arm"] == arm and run["after"] == journal.fingerprint(path), "training endpoint")
        d = memory(path)
        # Also evaluate the first blocks to distinguish elapsed training from scene changes.
        require(d.n == 192+48*len(arm),"history")
        advance(d,q[0],np.zeros(29,dtype=np.int64),False)
        center = d.n*q-d.sx
        c = coefficient(d)
        currents[arm] = dict(linear=(center@c.T).tolist(),signed=(np.sign(center)@c.T).tolist())
    return dict(training=journal.fingerprint(root/"train/meta.json"),source=journal.fingerprint(Path(__file__)),
                currents=currents)


def lookup(record,arm,task):
    require(arm in lab.TRAIN and 50 <= task <= 61, "unknown condition")
    return record["currents"][arm]["signed"][task-50]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve the original prediction")
    record = predict(args.archive)
    journal.store(args.output,record)
    print(journal.fingerprint(args.output))
    for arm in lab.TRAIN:
        for cue in "pz":
            v = [lookup(record,arm,i)[k.PORTS.index(cue)] for i in range(50,62)]
            print(arm,cue,"".join("+" if x>=0 else "-" for x in v),v)
