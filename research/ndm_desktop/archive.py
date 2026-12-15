"""Lossless archive of one noninteractive model-only Debian run."""

import argparse
import gzip
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

from .model import digest
from .vm import HEIGHT, WIDTH, perimeter

SIZE = WIDTH * HEIGHT * 3


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(events):
    cfg = events[0]
    check(cfg["kind"] == "start" and cfg["batch"], "operator run")
    check(
        all(
            e["kind"] in {"start", "received", "passive", "live", "restart", "tail", "final", "stop"}
            for e in events
        ),
        "manual input, abort or invalid event",
    )
    check(all(e["kind"] != "received" or not e["value"].strip("ab") for e in events), "text")
    rows = [e for e in events if e["kind"] != "received"]
    sequence = ["start"] + ["passive"] * cfg["passive"] + ["live"] * cfg["steps"]
    if cfg["restart"]:
        sequence.insert(1 + cfg["passive"] + cfg["restart"], "restart")
    check([e["kind"] for e in rows] == sequence + ["tail", "final", "stop"], "incomplete run")
    seq = [e for e in events if e["kind"] == "live"]
    check(
        all(
            e["result"]["step"] == i and e["result"]["action"] == e["applied"]
            for i, e in enumerate(seq, 1)
        ),
        "model actions differ",
    )
    return cfg


def keys(events):
    return list(dict.fromkeys(e["rgb"] for e in events if "rgb" in e))


def encode(raw, output):
    payload = (raw / "journal.jsonl").read_bytes()
    events = [json.loads(row) for row in payload.splitlines()]
    validate(events)
    for e in events:
        if e["kind"] in ("restart", "final"):
            file = "restart.ndm" if e["kind"] == "restart" else "end.ndm"
            check(digest((raw / file).read_bytes()) == e["sha256"], "checkpoint hash")
    output.mkdir(parents=True)
    (output / "journal.jsonl.gz").write_bytes(gzip.compress(payload, mtime=0))
    with (
        (output / "frames.xor.gz").open("xb") as file,
        gzip.GzipFile(fileobj=file, mode="wb", compresslevel=3, mtime=0) as stream,
    ):
        previous = np.zeros(SIZE, dtype=np.uint8)
        for key in keys(events):
            check(len(key) == 64 and key.isalnum(), "hash syntax")
            frame = gzip.decompress((raw / "frames" / f"{key}.rgb.gz").read_bytes())
            check(len(frame) == SIZE and digest(frame) == key, "frame integrity")
            image = Image.frombytes("RGB", (WIDTH, HEIGHT), frame)
            check(perimeter(image), "inactive surface")
            current = np.frombuffer(frame, dtype=np.uint8)
            stream.write(np.bitwise_xor(previous, current).tobytes())
            previous = current


def decode(folder):
    with gzip.open(folder / "journal.jsonl.gz", "rt") as source:
        events = [json.loads(line) for line in source]
    validate(events)
    frames = {}
    previous = np.zeros(SIZE, dtype=np.uint8)
    with gzip.open(folder / "frames.xor.gz", "rb") as stream:
        for key in keys(events):
            delta = stream.read(SIZE)
            check(len(delta) == SIZE, "frame size")
            previous ^= np.frombuffer(delta, dtype=np.uint8)
            raw = previous.tobytes()
            check(digest(raw) == key, "archive hash")
            frames[key] = raw
        check(not stream.read(1), "trailing frame")
    return events, frames


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("output", type=Path)
    cli = parser.parse_args()
    encode(cli.raw, cli.output)
    decode(cli.output)
