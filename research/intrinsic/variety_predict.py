"""H171. Predict the local current on the second image from the first, before testing."""
import argparse
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import variety_study as lab, terminal_audit as k
from .learning_lag import coefficient
from .order_replay import memory


def predict(root):
    study = k.read(root/"study.json")
    meta = k.read(root/"train/meta.json")
    require(study["study"] == meta["protocol"] == "H171" and meta["completed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and study["setup"] == journal.fingerprint(root/"setup/meta.json"), "lesson receipt")
    setup,_ = lab.setup(root)
    images = {}
    for entry in setup["entries"]:
        if entry["index"] >= 34:
            raw = k.pixels(root/"setup",entry["image"]).translate(k.ATTENUATE)
            grid = np.frombuffer(raw,np.uint8).reshape(800,1280,3).sum(2,dtype=np.int16)
            images[entry["index"]] = lab.course.image(grid)
    forecasts = {}
    for arm,run in zip(lab.ARMS,meta["runs"],strict=True):
        path = root/f"train/states/{arm}-0.nvm"
        require(run["arm"] == arm and run["after"] == journal.fingerprint(path), "training endpoint")
        d = memory(path)
        # No access to quiz images, motor measurements or task outcomes.
        forecasts[arm] = [(coefficient(d) @ (d.n*images[i]-d.sx)).tolist() for i in range(34,42)]
    return dict(training=journal.fingerprint(root/"train/meta.json"),source=journal.fingerprint(Path(__file__)),
                currents=forecasts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve the original prediction")
    record = predict(args.archive)
    journal.store(args.output,record)
    print(journal.fingerprint(args.output))
    for arm,values in record["currents"].items():
        for cue in "wx":
            print(arm,cue,[v[k.PORTS.index(cue)] for v in values])
