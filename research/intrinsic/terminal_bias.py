"""H105. One fixed visual reference against observed motor asymmetry, offline.

python3 -B -m intrinsic.terminal_bias H105 > bias.json
No sampling, replay, model call, parameter estimation or key-specific adjustment.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from observatory import journal, sensory_audit
from . import terminal_audit as audit
from .audit import require
from .rounding import GOLDEN, MASK, mix64

PORTS = audit.PORTS
OUT = 256


def sources():
    """Same integer division, splitmix finalizer and f32 gain as the H105 build."""
    step = audit.N//(2*OUT)
    centers = (2*np.arange(OUT)+1)*step
    cells = np.stack([centers-centers%5+1+k+k//4 for k in range(len(PORTS))])
    require(len(np.unique(cells)) == cells.size and np.all(cells % 5 != 0)
            and all(np.array_equal(np.bincount(ids//(audit.N//8)), [32]*8) for ids in cells),
            "source geometry")
    codes = np.array([mix64((int(i)+GOLDEN*audit.SEED) & MASK)
                      for i in cells.flat], dtype=np.uint64).reshape(cells.shape)
    gain = np.float32(.65) + ((codes >> 8) & 65535).astype(np.float32)*np.float32(.7/65536)
    return (codes & 255).astype(int), gain.astype(np.float64)


def rates(sensor):
    rgb = np.frombuffer(sensor, dtype=np.uint8).reshape(800, 1280, 3)
    gray = sensory_audit.features(rgb, 16)["gray"]
    return (gray*np.float32(120.)).astype(np.float64)


def ranks(values):
    """Largest first. Give equal observations their mean rank."""
    x = np.asarray(values)
    return 1+(x[:, None] < x).sum(axis=1)+((x[:, None] == x).sum(axis=1)-1)/2


def spearman(x, y):
    if not np.ptp(x) or not np.ptp(y):
        return None
    return float(np.corrcoef(ranks(x), ranks(y))[0, 1])


def reference(root, row):
    setup = audit.read(root/"setup/meta.json")
    before = setup["entries"][0]["before"]
    require(row["i"] == row["task"] == 0 and row["image"] == setup["entries"][0]["image"]
            and all(e["before"] == before for e in setup["entries"]), "unexpected screen")
    actual = audit.pixels(root/"train", row["sensor"])
    require(actual == audit.pixels(root/"train", row["image"]).translate(audit.ATTENUATE),
            "training attenuation")
    blank = audit.pixels(root/"setup", before).translate(audit.ATTENUATE)
    hz, empty = rates(actual), rates(blank)
    channels, gains = sources()
    # Ideal input before the sensory cell's refractory period, per 10 ms.
    estimates = dict(direct=.01*(gains*hz[channels]).sum(axis=1),
                     blank=.01*(gains*empty[channels]).sum(axis=1),
                     unweighted=.01*hz[channels].sum(axis=1), gain_sum=gains.sum(axis=1))
    data = dict(raw=row["image"], sensor=row["sensor"], before=before, hz=hz.tolist(),
                blank_hz=empty.tolist(), channels=[len(set(cs)) for cs in channels],
                rank=ranks(estimates["direct"]).tolist(), **{k: v.tolist() for k, v in estimates.items()})
    return data, estimates


def sample(root, phase):
    folder = root/phase
    meta = audit.read(folder/"meta.json")
    require(meta.get("completed") and meta["role"] == phase and meta["protocol"] == "H105"
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["setup"] == journal.fingerprint(root/"setup/meta.json")
            and meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl"),
            "archive integrity")
    arms = audit.TRAIN if phase == "train" else audit.TESTS
    groups = {k: [] for k in (*arms, "all")}
    with (folder/"journal.jsonl").open() as stream:
        for run, plan in zip(meta["runs"], audit.schedule(phase), strict=True):
            require(all(run[k] == v for k, v in plan.items()), "schedule")
            arm = run["arm"]
            previous, ever = run["previous"], 0
            for j in range(run["count"]):
                row = json.loads(next(stream))
                if not j:
                    traffic = row["net"]["bins"][0]["traffic"]
                    prev = [sum(traffic[i:i+8])//4 for i in range(0, 64, 8)]
                if run["first"]+j == 0:
                    first = row
                observe = phase == "train" and arm != "free" and j%16 < 6
                require((row["arm"], row["i"], row["executed"]) == (arm, run["first"]+j, previous)
                        and row["role"] == ("observe" if observe else "own")
                        and row["sent"] == ([] if observe else row["net"]["keys"]), "own choice")
                prev, ever = audit.neural(row, run["tick"]+audit.TICKS*j, prev, ever, run["binary"] == "fixed")
                previous = row["sent"]
                if not observe:
                    totals = np.sum([b["motor_arrivals"] for b in row["net"]["bins"]], axis=0)
                    record = (totals, row["net"]["motor"], [previous == [k] for k in PORTS])
                    groups[arm].append(record)
                    groups["all"].append(record)
            require(previous == run["pending"], "pending echo")
        require(next(stream, None) is None, "additional windows")
    require(len(groups["all"]) == (432 if phase == "train" else 128), "own window count")
    return first, groups, meta["hashes"]["journal.jsonl"]


def compare(records, predictions):
    arrivals, spikes, wins = np.asarray(records, dtype=np.int64).sum(axis=0)
    outcomes = dict(arrivals=arrivals/(audit.TICKS*len(records)), spikes=spikes, wins=wins)
    rho = {k: {o: spearman(x, y) for o, y in outcomes.items()} for k, x in predictions.items()}
    return dict(windows=len(records), silent=len(records)-int(wins.sum()), spearman=rho,
                **{k: v.tolist() for k, v in outcomes.items()})


def run(root):
    study = audit.read(root/"study.json")
    require(study["study"] == "H105" and study["sources"]["keys.rs"] ==
            "4a94c248f70a538f273b09838ca5c7e440e14e0c75bdf7ddfe7d2ce20564f93f" and
            study["sources"]["fixed.rs"] ==
            "3d022ef31f82c99b0933b219d5d6a9ed8ab8219533cd3812d22ab381def78d3c", "unknown H105 build")
    result = dict(ports=PORTS, journals={})
    for phase in ("train", "tests"):
        first, groups, digest = sample(root, phase)
        if phase == "train":
            result["reference"], predictions = reference(root, first)
        result["journals"][phase] = digest
        result[phase] = {k: compare(v, predictions) for k, v in groups.items()}
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    print(json.dumps(run(cli.parse_args().archive), indent=2, allow_nan=False))
