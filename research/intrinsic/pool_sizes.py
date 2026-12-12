"""H119. Address and delivery check at seven sizes, without running a new brain."""
import argparse
import os
from pathlib import Path

import numpy as np

from observatory import journal
from .audit import require
from .pool_coverage import BLOCKS, CONTACTS, P, PORTS, arrivals, code, match, read, traces, wiring
from .scale_audit import SIZES, build


def groups(ids, width):
    return (2*(ids//width)+(ids % 5 == 0)).astype(int)


def addresses(root, n, limit):
    """H106 copy assignment. Exclude the actual motor sources for each size."""
    width = n//8
    slots = np.arange(16)
    local = np.stack([2*slots+k if k < 2 else 16*k+slots for k in range(P)])
    original = (np.arange(8)[None, :, None]*width+local[:, None, :]).reshape(P, 128).astype("<u4")
    if n == 1_000_000:
        path = root.parent/"setup-H107/contacts.bin"
        require(journal.fingerprint(path) == CONTACTS, "H114 motor sources")
        motors = np.fromfile(path, dtype="<u4").reshape(4, P, 256)[3]
    else:
        j = np.arange(256)
        base = ((j//32)*12500 + 640 + 375*(j%32) if n == 100_000 else (2*j+1)*(n//512))
        k = np.arange(P)[:, None]
        motors = base-base%5+1+k+k//4
    require(np.unique(motors).size == P*256 and np.all(motors % 5) and motors.max() < n and
            np.unique(original).size == P*128 and not np.intersect1d(original, motors).size, "collision")
    # Scan a bounded prefix of each region. Do not allocate an n-cell simulation.
    ids = (np.arange(8)[:, None]*width+np.arange(min(width, limit))).ravel()
    ids = ids[~np.isin(ids, np.concatenate([motors.ravel(), original.ravel()]), kind="sort")]
    quota = 2*np.stack([np.bincount(g, minlength=16) for g in groups(original, width)])
    return original, ids, quota


def routed(n, ids, quota):
    """Rebuild the shifted H116 panel. Report impossible block slots before matching."""
    h = code(ids)
    on, off = (h >> 28) & 15, (h >> 32) & 15
    valid = (on ^ off) == 10
    classes = 256*on[valid]+(h[valid] & 255)
    counts = np.bincount(classes.astype(int), minlength=4096).reshape(16, 256)
    need = np.bincount(np.arange(P) % 16)[:, None]
    gap = int(np.maximum(need-counts, 0).sum())
    if gap:
        return None, gap
    out = np.empty((P, BLOCKS), dtype="<u4")
    for k in range(P):
        selected = valid & (on == k % 16)
        available = ids[selected]
        options = [{} for _ in range(BLOCKS)]
        for c, g, i in zip(h[selected] & 255, groups(available, n//8), available, strict=True):
            options[c].setdefault(g, i)
        out[k] = match(options, quota[k])
        valid[np.searchsorted(ids, out[k])] = False
    actual = np.stack([np.bincount(g, minlength=16) for g in groups(out, n//8)])
    require(np.unique(out).size == P*BLOCKS and np.array_equal(actual, quota), "quota or overlap")
    return out, 0


def run(root, out):
    build(root.parent/"H106")
    prior = read(root.parent/"setup-H116/coverage.json")
    require(prior["training"] == journal.fingerprint(root/"train/meta.json"), "training provenance")
    records = {}
    for n in SIZES:
        scans = []
        for limit in (125_000, 250_000):
            orig, pool, quota = addresses(root, n, limit)
            panel, gap = routed(n, pool, quota)
            scans.append(dict(prefix=min(n//8, limit), eligible=len(pool), shortage=gap))
            if not gap or limit >= n//8:
                break
        entry = dict(scans=scans, tables={})
        for name, ids in (("original", orig), ("shifted", panel)):
            if ids is None:
                continue
            fields, cov = wiring(ids, name)
            if n == 1_000_000:
                require(cov == prior["coverage"][name], "H116 wiring replication")
            if name == "original":
                require(max(cov["on"]+cov["off"]) <= 2048, "coverage bound")
            entry["tables"][name] = dict(coverage=cov, fields=fields)
        records[n] = entry
    # The same recorded discharges for every size, loaded only after choosing all tables.
    samples = list(traces(root))
    for n, entry in records.items():
        for name, table in entry["tables"].items():
            fields = table.pop("fields")
            events = []
            for sample, intervals in samples:
                k = PORTS.index(sample["key"])
                amounts = [arrivals(x, fields)["pulses"] for x in intervals]
                if name == "shifted":
                    require(all(v == [int(x.sum())]*P for v, x in zip(amounts, intervals, strict=True)),
                            "loss or duplication")
                events.append(dict(i=sample["i"], key=sample["key"], own=[v[k] for v in amounts],
                                   all_hits=[sum(x > 0 for x in v) for v in amounts]))
            hits = [sum(e["own"][t] > 0 for e in events) for t in (0, 1)]
            if n == 1_000_000:
                require(hits == [prior["summary"][t][name]["own"]["hits"] for t in ("t0", "full")],
                        "H116 response mismatch")
            table.update(events=events, hits=hits)
            counts = table["coverage"]["on"]+table["coverage"]["off"]
            print(n, entry["scans"], name, min(counts), max(counts), hits)
    require(not out.exists() and not out.is_relative_to(root), "need new private output")
    journal.store(out, dict(training=prior["training"], sizes=records))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    run(args.archive.resolve(), args.output.resolve())
