"""H123. Replay individual motors on measured arrivals without coupling to the VM."""
import argparse
from collections import Counter
import gzip
from hashlib import file_digest
import json
import os
from pathlib import Path
import struct
import subprocess

import numpy as np

from observatory import journal
from .audit import require
from .long_audit import checked_lines
from .terminal_audit import PORTS, read


def motors(file, digest, tick, n):
    # Stream even the largest file, then load only the bounded header.
    with file.open("rb") as stream:
        require(file_digest(stream, "sha256").hexdigest() == digest, "checkpoint digest")
        stream.seek(0)
        tag, size = struct.unpack("<8sI", stream.read(12))
        require(tag[:2] == b"NV" and 0 < size < 32*2**20 and
                file.stat().st_size == 20+size+44*n, "layout")
        h = json.loads(stream.read(size))
    require((h["n"], h["tick"], h["seed"]) == (n, tick, 71), "wrong header")
    return h["motor"]


def groups(root):
    scaled = root.name == "H106"
    folder = root/("live" if scaled else "train")
    audit, meta = read(folder/"audit.json"), read(folder/"meta.json")
    require(meta["protocol"] == root.name and audit["replayed"] and
            audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "study identity")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == (56 if scaled else 512), "number of windows")
    runs = meta["runs"]
    require(len(runs) == (14 if scaled else 8), "number of checkpoints")
    for j in range(0, len(runs), 1 if scaled else 2):
        legs = runs[j:j+(1 if scaled else 2)]
        a = legs[0]
        n, tick = a.get("cells", 1_000_000), 48
        start = (root.parent if scaled else root)/a["old"]
        initial = motors(start, a["before"], tick, n)
        require(len(initial) == (2 if scaled else 29), "motor count")
        path, digest = a["old"], a["before"]
        batch, expected = [], []
        for leg in legs:
            i = leg["first"]
            require((leg["tick"], leg["old"], leg["before"], leg["count"]) ==
                    (tick, path, digest, 4 if scaled else 64), "discontinuous chain")
            tick += 32*leg["count"]
            path, digest = leg["save"], leg["after"]
            batch += rows[i:i+leg["count"]]
            expected.append(motors(root/path, digest, tick, n))
        label = f"{a['arm']}-{a['part']}" if scaled else a["arm"]
        yield label, n, batch, initial, expected, audit["manifest_sha256"]


def decode(spikes, arrivals):
    hits = spikes.sum(axis=0)
    ranks = list(zip(hits, -spikes.argmax(axis=0), arrivals.sum(axis=0), strict=True))
    best = max(ranks)
    return PORTS[ranks.index(best)] if best[0] and ranks.count(best) == 1 else None


def stats(indices, taps, spikes):
    keys = Counter(taps[i] for i in indices if taps[i] is not None)
    silent = sum(not spikes[i].any() for i in indices)
    return dict(windows=len(indices), keys=dict(keys), types=len(keys), taps=keys.total(), silent=silent,
                tie=len(indices)-silent-keys.total(), largest=max(keys.values(), default=0),
                spikes=int(spikes[indices].sum()))


def same_state(a, b):
    # JSON values written via serde_json::Value can print more places than
    # directly serialized f32. Compare the underlying f32 for numeric fields.
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(same_state(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(same_state(x, y) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return isinstance(a, (int, float)) and isinstance(b, (int, float)) and struct.pack("<f", a) == struct.pack("<f", b)
    return a == b


def compare(exe, n, rows, initial, expected, dest):
    arrivals = np.array([b["motor_arrivals"] for r in rows for b in r["net"]["bins"]], dtype=int)
    reference = np.array([b["motor"] for r in rows for b in r["net"]["bins"]])
    original = [next(iter(r["net"]["keys"]), None) for r in rows]
    data = dict(n=n, initial=initial, arrivals=arrivals.tolist())
    encoded = subprocess.check_output([exe], input=journal.compact(data).encode())
    runs = json.loads(encoded)
    require(same_state([r["rate"] for r in runs], [None, .001, .1, 1.]), "rates")
    hats = {name: [i for i, r in enumerate(rows) if name == (
        "scale" if len(rows) == 4 else "demo" if r["role"] == "observe" else "handover" if r["slot"] == 6 else "later")]
            for name in ("scale", "demo", "handover", "later")}
    require([len(v) for v in hats.values()] == ([4, 0, 0, 0] if len(rows) == 4 else [0, 48, 8, 72]), "roles")
    results = []
    for r in runs:
        spikes = np.array(r["spikes"], dtype=int).reshape(len(rows), 32, len(PORTS))
        keys = [decode(s, a) for s, a in zip(spikes, arrivals.reshape(spikes.shape), strict=True)]
        require(all(v in (0, 1) for v in np.unique(spikes)) and
                not np.any((arrivals == 0) & spikes.reshape(arrivals.shape)), "spontaneous spike")
        current = None
        if r["rate"] is None:
            require(np.array_equal(spikes.reshape(reference.shape), reference) and keys == original and
                    same_state(r["states"], expected), "original replay mismatch")
        else:
            samples = np.asarray(r["maintenance"])
            require(samples.shape == (32*len(rows)//10, 29, 4), "local update clock")
            x = samples[:, :, 0]
            current = dict(low=float(x.min()), high=float(x.max()), clamped=int((abs(x) == 25).sum()),
                           final_mean=float(x[-1].mean()), end_limits=[float(x[-1].min()), float(x[-1].max())])
        groups = {k: stats(i, keys, spikes) for k, i in hats.items() if i}
        changed = [i for i, k in enumerate(keys) if k != original[i]]
        results.append(dict(rate=r["rate"], current=current, groups=groups, first=next(iter(changed), None),
                            first_free=next((i for i in changed if rows[i]["role"] == "own"), None),
                            different=len(changed), keys=keys))
    with gzip.open(dest, "xb") as file:
        file.write(encoded)
    return results


def run(root, binary, dest):
    require(not dest.exists() and not dest.is_relative_to(root) and root.name in ("H106", "H114", "H120"),
            "private empty destination")
    dest.mkdir()
    tests = []
    for label, n, rows, initial, expected, manifest in groups(root):
        results = compare(binary, n, rows, initial, expected, dest/(label+".json.gz"))
        tests.append(dict(label=label, cells=n, results=results))
        print(label, [(r["rate"], r["groups"].get("later", r["groups"].get("scale"))["silent"], r["first_free"])
                      for r in results], flush=True)
    journal.store(dest/"summary.json", dict(study=root.name, manifest=manifest, binary=journal.fingerprint(binary),
                  plan=journal.fingerprint(Path(__file__).with_name("H123.md")), tests=tests))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "binary", "dest"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    run(args.archive.resolve(), args.binary.resolve(), args.dest.resolve())
