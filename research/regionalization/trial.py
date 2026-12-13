"""Generate equal sensory experiences and run the four unlabelled networks."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path
import gzip
import json
import subprocess
import numpy as np

SIZES = (1024, 2048, 4096, 8192, 16384)
SEEDS = range(24031, 24039)
WIDTH = 12
BLOCKS = 12
MODES = "ABCD"
TAGS = ("reference", "calibration", "retention", "transfer", "pairs")


def ensure(cond, message):
    if not cond:
        raise ValueError(message)


def dump(obj):
    return json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def save(file, doc):
    with file.open("xb") as f:
        f.write(gzip.compress(dump(doc), compresslevel=2, mtime=0))


def read(file):
    return json.loads(gzip.decompress(file.read_bytes()))


def generate(seed, blocks=BLOCKS):
    rng = np.random.default_rng(seed)
    proto = rng.permutation(256)[:36].reshape(4, 9)

    def choice(a, n):
        return rng.choice(a, n, replace=False)

    details = [[choice(np.setdiff1d(np.arange(256), v), 9) for _ in range(12)] for v in proto]

    def noisy(ids):
        mask = np.zeros(256, dtype=bool)
        mask[ids] = True
        mask[choice(np.flatnonzero(~mask), 18 - len(ids))] = True
        return mask

    def single(item, a, b, new=False):
        f, j = divmod(int(item), 4)
        return noisy([*choice(proto[f], a), *choice(details[f][j + 4 * int(new)], b)])

    windows = []
    for _ in range(blocks):
        # Each item appears four times, with recurring successive families.
        order = rng.permutation(4)
        ids = np.stack([rng.permutation(np.tile(np.arange(4), 4)) + 4 * f for f in order], axis=1)
        windows.append(np.stack([single(i, 7, 7) for i in ids.flatten()]))
    keys = {}
    for name, a, b, new in [
        ("reference", 8, 8, False),
        ("calibration", 5, 6, 2),
        ("retention", 4, 3, False),
        ("transfer", 3, 5, True),
    ]:
        items = rng.permutation(np.tile(np.arange(16), 4))
        keys[name] = items.tolist()
        windows.append(np.stack([single(i, a, b, new) for i in items]))
    pairs = list(combinations(range(4), 2))
    seq = rng.permutation(np.arange(64) % len(pairs))
    keys["pairs"] = [list(pairs[j]) for j in seq]
    joint = []
    for pair in keys["pairs"]:
        ids = []
        for f in pair:
            ids.extend(choice(proto[f], 3))
            ids.extend(choice(details[f][int(rng.integers(4, 8))], 2))
        joint.append(noisy(ids))
    windows.append(np.stack(joint))
    return np.stack(windows), keys


def receptors(seed, n):
    rng = np.random.default_rng(seed + 100000)
    first, offset = rng.integers(0, 256, (n, 2)).T
    second = (first + 1 + offset % 255) % 256
    return first, second


def sensory(seed, n, blocks=BLOCKS, world=None):
    patterns, labels = generate(seed if world is None else world, blocks)
    first, second = receptors(seed, n)
    lines = (
        np.packbits(patterns.transpose(0, 2, 1), axis=2, bitorder="little")
        .copy()
        .view("<u8")[:, :, 0]
    )
    # Two distinct exchangeable contacts. The only input to development is a bit history.
    return lines[:, first] | lines[:, second], labels


def unpack(v):
    raw = np.ascontiguousarray(v, dtype="<u8")
    return np.unpackbits(raw.view(np.uint8).reshape(-1, 8), axis=1, bitorder="little")


def independent(histories, seed):
    rng = np.random.default_rng(seed + 500000)
    mixed = histories.copy()
    for i, block in enumerate(histories[:BLOCKS]):
        shuffled = rng.permuted(unpack(block), axis=1)
        mixed[i] = np.packbits(shuffled, axis=1, bitorder="little").view("<u8")[:, 0]
    return mixed


def run(task):
    binary, out, seed, n, scramble = task
    histories, keys = sensory(seed, n)
    if scramble:
        histories = independent(histories, seed)
    job = dict(seed=seed, width=WIDTH, learning=BLOCKS, windows=histories.tolist())
    result = subprocess.run([binary], input=dump(job), stdout=subprocess.PIPE, check=True)
    records = [json.loads(line) for line in result.stdout.splitlines()]
    ensure([r["name"] for r in records] == list(MODES), "missing networks")
    doc = dict(n=n, seed=seed, inputs=job["windows"][BLOCKS:], keys=keys, graphs=records)
    if scramble:
        doc["independent"] = True
    save(out / f"{seed}_{n}.gz", doc)
    print(seed, n, [sum(h[0] for h in r["history"]) for r in records], flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 9), default=3)
    p.add_argument("--independent", action="store_true")
    args = p.parse_args()
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        list(
            pool.map(
                run,
                (
                    (args.binary.resolve(), args.out, seed, n, args.independent)
                    for n in SIZES
                    for seed in SEEDS
                ),
            )
        )


if __name__ == "__main__":
    main()
