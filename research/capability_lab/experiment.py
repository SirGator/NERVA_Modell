"""Independent circuits get matched sensory and teacher spike sequences."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess
import time

SEEDS = range(12101, 12117)
CELLS = (32, 64, 256)


def check(ok, why):
    if not ok:
        raise ValueError(why)


def rng(seed, mark):
    return random.Random(f"capability/1/{seed}/{mark}")


@dataclass(frozen=True)
class Setting:
    cells: int = 256
    bins: int = 4
    joint: bool = True
    rate: str = "native"
    repeats: int = 4
    broad: bool = True
    blind: bool = False

    @property
    def tag(self):
        return "-".join(str(int(v) if type(v) is bool else v) for v in asdict(self).values())


def settings():
    for cells, b, joint, rate, r, wide in itertools.product(
        CELLS, (2, 4), (False, True), ("native", "adaptive"), (1, 4), (True, False)
    ):
        yield Setting(cells, b, joint, rate, r, wide)
    for b, rate, r, wide in itertools.product(
        (8, 16), ("native", "adaptive"), (1, 4), (True, False)
    ):
        yield Setting(256, b, True, rate, r, wide)
    for rate in ("native", "adaptive"):
        yield Setting(rate=rate, blind=True)


def square(s):
    head = 32 * (s // 8) + 2 * (s % 8)
    return (head, head + 1, head + 16, head + 17)


def world(seed):
    perm = list(range(64))
    rng(seed, "assignment").shuffle(perm)
    draw = rng(seed, "orientation")
    targets = [None] * 256
    for s in range(64):
        diagonal = draw.randrange(2)
        for i, k in enumerate(square(s)):
            targets[k] = diagonal ^ int(i in (1, 2))
    cues = [x for s in perm for x in square(s)]
    return dict(order=perm, labels=targets, old=cues[:128], new=cues[128:], change=cues[:32])


def partition(seed, index, b, joint):
    p = list(range(16))
    rng(seed, f"layer-{index}-first").shuffle(p)
    q = list(range(16))
    rng(seed, f"layer-{index}-second").shuffle(q)
    if joint:
        return [[v % b for v in x] for x in (p, q)]
    return [[v // b % b for v in p], [v % b for v in p]]


def request(seed, t, *, all_probes=False):
    w = world(seed)
    blind = t.blind

    def sense(x):
        return x // 16 * 16 if blind else x

    def block(items, group, first, count, flip=False):
        result = []
        for i in range(first, first + count):
            seq = list(items)
            rng(seed, f"{group}-{i}").shuffle(seq)
            result.extend([sense(x), w["labels"][x] ^ int(flip)] for x in seq)
        return result

    events = [
        block(w["old"], "old", 0, t.repeats),
        block(w["new"], "fresh", 0, 1) if t.broad else block(w["new"][:32], "fresh", 0, 4),
        block(w["change"], "revision", 0, 1, True),
        block(w["change"], "revision", 1, 3, True),
        block(w["change"], "revision", 4, 4, True),
    ]
    n = t.cells // (t.bins * t.bins)
    audit = list(range(256)) if all_probes else rng(seed, "audit").sample(range(256), 4)
    return dict(
        bins=t.bins,
        planes=[partition(seed, i, t.bins, t.joint) for i in range(n)],
        joint=t.joint,
        rate=t.rate,
        blocks=events,
        probes=list(map(sense, range(256))),
        audit=audit,
    )


def dump(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()


def signature(obj):
    return hashlib.sha256(dump(obj)).hexdigest()


def query(binary, rows):
    raw = b"".join(dump(item) + b"\n" for _, item in rows)
    out = subprocess.run(
        [binary.resolve(), "capacity"], input=raw, stdout=subprocess.PIPE, check=True
    )
    for (spec, config), line in zip(rows, out.stdout.splitlines(), strict=True):
        yield dict(setting=asdict(spec), request=signature(config), run=json.loads(line))


def save(file, doc):
    check(not file.exists(), "output exists")
    tmp = file.with_suffix(".part")
    with tmp.open("xb") as f:
        f.write(gzip.compress(dump(doc), compresslevel=2, mtime=0))
    tmp.rename(file)


def read(file):
    return json.loads(gzip.decompress(file.read_bytes()))


def collect(binary, out, workers=2):
    start = time.monotonic()

    def one(seed):
        rows = [(t, request(seed, t)) for t in settings()]
        records = list(query(binary, rows))
        check(len(records) == len({t.tag for t, _ in rows}) == 114, "grid")
        save(out / f"{seed}.json.gz", records)
        print(seed, len(records), round(time.monotonic() - start, 1), flush=True)

    check(1 <= workers <= 8, "workers")
    out.mkdir(exist_ok=False)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, SEEDS))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=2)
    collect(**vars(p.parse_args()))
