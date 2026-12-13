"""Additional calibration with a per-control limit on the development set only."""

import argparse
from pathlib import Path
from passage_memory import corpus as c
from document_memory import corpus as files
from . import infer, native


def calibrate(binary, gate, folder, dev, out):
    config = infer.gate(gate, binary)
    events = files.read(dev)["events"]
    labels = files.read(folder / "dev-labels.json")
    scores = native.score(binary, [e["x"] for e in events], config["learned"]["weights"])
    bound = []
    for role in ("unrelated", "related"):
        values = [s for s, (_, kind) in zip(scores, labels, strict=True) if kind == role]
        c.check(len(values) == 64, "wrong development partition")
        bound.append(sorted(values, reverse=True)[3] + 1)
    floor = max(bound)
    for event, val in zip(events, scores, strict=True):
        event["learned"] = val
    thresholds = {e["learned"] for e in events} | {max(scores) + 1}
    valid = sorted([t for t in thresholds if t >= floor], reverse=True)

    def rate(t, role):
        rows = [(e, idx) for e, (idx, k) in zip(events, labels, strict=True) if k == role]
        return sum(
            (e["learned"] >= t and e["hybrid"] == idx) if role == "changed" else e["learned"] < t
            for e, idx in rows
        ) / len(rows)

    def quality(t):
        return 0.5 * rate(t, "changed") + 0.25 * (rate(t, "unrelated") + rate(t, "related"))

    cut = max(valid, key=quality)
    details = dict(
        gate=native.digest(gate),
        cut=cut,
        utility=quality(cut),
        rates={k: rate(cut, k) for k in ("changed", "unrelated", "related")},
    )
    c.check(
        all(details["rates"][k] >= 61 / 64 for k in ("related", "unrelated")), "budget exceeded"
    )
    files.write(out, details)
    print("care", cut, details["rates"], flush=True)


def threshold(gate, path):
    conf = files.read(path)
    c.verify(gate, conf["gate"])
    return conf["cut"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "gate", "folder", "dev", "out"):
        p.add_argument(name, type=Path)
    calibrate(**vars(p.parse_args()))
