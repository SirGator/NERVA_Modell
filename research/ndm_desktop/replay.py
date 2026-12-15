"""Repeat the native sensor stream without a VM. Never apply the replay actions."""

import argparse
import gzip
import json
import os
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from .archive import SIZE, check, decode
from .model import BIN, command, connected, digest
from .vm import ACTIONS


def changes(previous, current):
    if previous is current:
        return 0
    a = np.frombuffer(previous, np.uint8)
    b = np.frombuffer(current, np.uint8)
    # Pixel cardinality, not channel count. Pack three bytes into one 3-byte field.
    return int(np.count_nonzero(a.view("V3") != b.view("V3")))


def run(folder, cfg, rows, images, arm, states):
    history = []
    previous = bytes(SIZE)
    with connected(folder, command(cfg["seed"], cfg["sensor"], arm == "frozen")) as model:
        for i, frame in enumerate(rows, 1):
            raw = images[frame["rgb"]]
            response = model.step(raw)
            check(
                response["step"] == i and response["pixels"] == changes(previous, raw),
                "clock or pixels",
            )
            history.append(response)
            if arm == "joint":
                check(response == frame["result"], f"response mismatch {i}")
                if i in states:
                    actual = model.save(folder / f"check-{i}.ndm")
                    check(actual == states[i], f"state mismatch {i}")
            if arm == "frozen":
                check(not response["changes"] and not response["growth"], "frozen plasticity")
            previous = raw
    return history


def summarize(rows, original):
    stream = rows[1:]
    return {
        "first": rows[0],
        "remaining": len(stream),
        "after_first": {
            k: sum(x[k] for x in stream) for k in ("pixels", "spikes", "changes", "growth", "limited")
        },
        "end_edges": rows[-1]["edges"],
        "same_action_after_first": sum(
            x["action"] == y["action"] for x, y in zip(stream, original[1:])
        ),
        "changed_frames_after_first": sum(bool(x["pixels"]) for x in stream),
        "silent_after_first": sum(not x["spikes"] for x in stream),
        "actions_after_first": dict(Counter(x["action"] for x in stream)),
    }


def evaluate(folder):
    events, frames = decode(folder)
    cfg = events[0]
    states = {e["step"]: e["sha256"] for e in events if e["kind"] in ("restart", "final")}
    live = [e for e in events if e["kind"] == "live"]
    passive = [e for e in events if e["kind"] == "passive"]
    after = live[1:] + [next(e for e in events if e["kind"] == "tail")]
    check(len(live) == len(passive) == cfg["steps"], "expected balanced control")
    check(all(b["captured_us"] - a["us"] >= 100000 for a, b in zip(live, after)), "exposure")
    binary = digest(BIN.read_bytes())
    summary = {"checkpoint_sha256": states, "distinct_frames": len(frames)}
    trials = {}
    with TemporaryDirectory() as tmp:
        for arm in ("joint", "frozen", "passive"):
            data = run(Path(tmp), cfg, passive if arm == "passive" else live, frames, arm, states)
            trials[arm] = data
            summary[arm] = summarize(data, trials["joint"])
    check(binary == digest(BIN.read_bytes()), "model changed")
    summary["elapsed_us"] = after[-1]["captured_us"] - live[0]["captured_us"]
    summary["received"] = sum(len(e["value"]) for e in events if e["kind"] == "received")
    summary["responses"] = {}
    for action in ACTIONS:
        pairs = [(a, b) for a, b in zip(live, after, strict=True) if a["applied"] == action]
        values = [changes(frames[a["rgb"]], frames[b["rgb"]]) for a, b in pairs]
        summary["responses"][action] = {
            "attempts": len(pairs),
            "different": sum(v > 0 for v in values),
            "pixels": sum(values),
        }
    return summary, trials


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true", help="write new results once")
    args = parser.parse_args()
    summary, trials = evaluate(args.folder)
    report = json.dumps(summary, indent=2, sort_keys=True) + "\n"
    history = json.dumps(trials, sort_keys=True).encode()
    file = args.folder / "summary.json"
    runs = args.folder / "replay.json.gz"
    if args.record:
        with file.open("x") as f:
            f.write(report)
        with runs.open("xb") as f:
            f.write(gzip.compress(history, mtime=0))
    else:
        check(
            file.read_text() == report and gzip.decompress(runs.read_bytes()) == history, "trial drift"
        )
    print(report, end="")


if __name__ == "__main__":
    main()
