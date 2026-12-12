"""H107. Four passive source tables, with no simulation or choice evaluation.

contacts.bin is a headerless C-order array of little-endian u32 core IDs,
indexed by [table, H105 port, slot] with dimensions [4, 29, 256].
0 uses the original H105 indices. 1 draws one 29x32 sample without
replacement per region, in ascending region order, with default_rng(71).
2 and 3 use slot c for visual channel c in region c//32. Within that
region and channel, take the first 29 cells by ID (2) or by increasing
(absolute gain error from one, ID) (3). Port k takes rank (k+c)%29.
Each table separately excludes inhibitory cells and local IDs below 464.
The images are used only to describe completed tables, never to select IDs.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np

from observatory import journal
from . import terminal_bias as bias
from .audit import require

N, SEED = 1_000_000, 71
REGION, WIDTH, PORTS = N//8, 256, 29
SHAPE = (4, PORTS, WIDTH)
NAMES = ("original", "random", "channel", "channel_gain")


def projection(ids):
    """Vectorised H103 mix and gain. All ID arithmetic wraps modulo 2^64."""
    x = ids.astype(np.uint64) + np.uint64(SEED*bias.GOLDEN & bias.MASK)
    x = (x ^ (x >> 30))*np.uint64(0xbf58476d1ce4e5b9)
    x = (x ^ (x >> 27))*np.uint64(0x94d049bb133111eb)
    x ^= x >> 31
    gain = np.float32(.65) + ((x >> 8) & 65535).astype(np.float32)*np.float32(.7/65536)
    return (x & 255).astype(int), gain.astype(np.float64)


def tables():
    data = np.empty(SHAPE, dtype="<u4")
    ports = np.arange(PORTS)
    base = (2*np.arange(WIDTH)+1)*(N//(2*WIDTH))
    data[0] = base-base%5+(ports+ports//4+1)[:, None]
    rng = np.random.default_rng(SEED)
    local = np.arange(464, REGION, dtype=np.uint32)
    local = local[local%5 != 0]
    for r in range(8):
        ids = local + r*REGION
        data[1, :, r*32:(r+1)*32] = rng.choice(ids, size=(PORTS, 32), replace=False)
        channels, gains = projection(ids)
        for c in range(32*r, 32*(r+1)):
            pool = np.flatnonzero(channels == c)
            require(len(pool) >= PORTS, "too few sources")
            order = np.lexsort((ids[pool], np.abs(gains[pool]-1)))
            rank = (ports+c)%PORTS
            data[2, :, c] = ids[pool[rank]]
            data[3, :, c] = ids[pool[order[rank]]]
    return data


def validate(data):
    require(data.shape == SHAPE and data.dtype == np.dtype("<u4") and data.flags.c_contiguous,
            "expected contiguous little-endian source IDs")
    channels, gains = projection(data)
    require(np.all(data < N) and np.all(data%5 != 0) and np.all(data%REGION >= 464),
            "source outside core, inhibitory or in copy field")
    require(all(len(np.unique(t)) == PORTS*WIDTH for t in data), "repeated source within table")
    require(np.all(data//REGION == np.arange(WIDTH)//32), "regional allocation")
    require(np.all(channels[2:] == np.arange(WIDTH)), "unbalanced receptor assignment")
    old_channels, old_gains = bias.sources()
    require(np.array_equal(channels[0], old_channels) and np.array_equal(gains[0], old_gains),
            "different H105 projection")
    for i, ids in enumerate(data.flat):
        code = bias.mix64((int(ids)+SEED*bias.GOLDEN) & bias.MASK)
        require(channels.flat[i] == code & 255 and
                gains.flat[i] == np.float32(.65)+np.float32((code >> 8) & 65535)*np.float32(.7/65536),
                "source hash mismatch")
    return channels, gains


def spread(values):
    return dict(mean=float(values.mean()), sd=float(values.std()), minimum=float(values.min()),
                maximum=float(values.max()), span=float(np.ptp(values)), per_port=values.tolist())


def run(root, out):
    os.umask(0o077)
    require(not out.is_relative_to(root), "use a new folder outside the archive")
    data = tables()
    channels, gains = validate(data)
    meta = bias.audit.read(root/"train/meta.json")
    log = root/"train/journal.jsonl"
    require(meta.get("completed") and meta["protocol"] == "H105" and meta["role"] == "train"
            and meta["hashes"]["journal.jsonl"] == journal.fingerprint(log)
            and meta["setup"] == journal.fingerprint(root/"setup/meta.json"), "incorrect H105 archive")
    with log.open() as f:
        ref, expected = bias.reference(root, json.loads(next(f)))
    images = {"start": np.array(ref["hz"]), "blank": np.array(ref["blank_hz"])}
    details = []
    for i, name in enumerate(NAMES):
        direct = {k: spread(.01*(gains[i]*rates[channels[i]]).sum(axis=1)) for k, rates in images.items()}
        details.append(dict(index=i, name=name, max_abs_gain_error=float(np.abs(gains[i]-1).max()),
                            unique_channels=[len(np.unique(v)) for v in channels[i]], **direct))
    for key, field in (("start", "direct"), ("blank", "blank")):
        require(np.array_equal(details[0][key]["per_port"], expected[field]), "H105 input mismatch")
    out.mkdir(parents=True)
    binary = out/"contacts.bin"
    with binary.open("xb") as f:
        data.tofile(f)
    require(binary.read_bytes() == data.tobytes(order="C"), "table write mismatch")
    summary = dict(sha256=journal.fingerprint(binary), shape=SHAPE, dtype="<u4", ports=bias.PORTS,
                   seed=SEED, n=N, numpy=np.__version__, sensor=ref["sensor"], blank=ref["before"],
                   tables=details)
    journal.store(out/"summary.json", summary)
    print(summary["sha256"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    run(args.archive.resolve(), args.output.resolve())
