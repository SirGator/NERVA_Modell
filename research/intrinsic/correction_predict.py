"""H174. Predict visible-cue currents using the verified blank previews alone."""
import argparse
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import correction_study as lab, terminal_audit as k
from .learning_lag import coefficient
from .order_replay import memory
from .repeat_lesson import image


def predict(root):
    study = k.read(root/"study.json")
    meta = k.read(root/"train/meta.json")
    require(study["study"] == meta["protocol"] == "H174" and meta["completed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and study["setup"] == journal.fingerprint(root/"setup/meta.json"), "lesson receipt")
    setup,_ = lab.setup(root)
    previews = []
    for entry in setup["entries"]:
        raw = k.pixels(root/"setup",entry["image"]).translate(k.ATTENUATE)
        grid = np.frombuffer(raw,np.uint8).reshape(800,1280,3).sum(2,dtype=np.int16)
        previews.append(image(grid))
    q = np.stack(previews)
    currents = {}
    for arm,run in zip(lab.TRAIN,meta["runs"],strict=True):
        path = root/f"train/states/{arm}-0.nvm"
        require(run["arm"] == arm and run["after"] == journal.fingerprint(path), "training endpoint")
        d = memory(path)
        center = d.n*q-d.sx
        c = coefficient(d)
        currents[arm] = dict(linear=(center@c.T).tolist(),signed=(np.sign(center)@c.T).tolist())
    return dict(training=journal.fingerprint(root/"train/meta.json"),source=journal.fingerprint(Path(__file__)),
                currents=currents)


def lookup(record,arm,task):
    branch = "correct" if arm == "linear" else arm
    require(arm in lab.ARMS and task in lab.desk.INDICES, "unknown condition")
    return record["currents"][branch]["linear" if arm == "linear" else "signed"][task-34]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve the original prediction")
    record = predict(args.archive)
    journal.store(args.output,record)
    print(journal.fingerprint(args.output))
    for arm in lab.ARMS:
        for cue in "pz":
            values = [lookup(record,arm,i)[k.PORTS.index(cue)] for i in lab.desk.INDICES]
            print(arm,cue,"".join("+" if v >= 0 else "-" for v in values),values)
