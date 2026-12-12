"""H132. Compare each gated response to the same history with the last screen held."""
import argparse
from collections import Counter
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from .audit import require
from .binding_exposure import permutation, TARGETS
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .phase_build import verify, PROFILES
from .terminal_audit import read, N, PORTS


def statistics(samples):
    """Use one relabelling for both sides of each pair and for all trials."""
    matrix = np.zeros((len(PORTS), len(TARGETS)), np.int64)
    changes = gained = lost = both = 0
    for target, a, b in samples:
        changes += a != b
        gained += a == target != b
        lost += b == target != a
        both += a == b == target
        for key, sign in ((a, 1), (b, -1)):
            if key is not None:
                matrix[PORTS.index(key), TARGETS.index(target)] += sign
    delta = gained-lost
    # Subtract a constant from each column. Every injection uses it once.
    offset = matrix.min(axis=0)
    dist = permutation(matrix-offset)
    hist = {j+int(offset.sum()): int(n) for j, n in enumerate(dist) if n}
    total = sum(hist.values())
    diff = sum((a is not None)-(b is not None) for _, a, b in samples)
    require(total == math.perm(29, 5) and hist.get(delta, 0) > 0 and
            max(abs(k) for k in hist) <= changes and
            29*sum(k*v for k, v in hist.items()) == total*diff, "reference arithmetic")
    return dict(n=len(samples), actual=gained+both, held=lost+both, gained=gained, lost=lost,
                both=both, delta=delta, switches=changes, emission_difference=diff,
                at_least=sum(n for k, n in hist.items() if k >= delta), total=total, histogram=hist)


def motor(net, target):
    k = PORTS.index(target)
    return dict(choice=(net["keys"] or [None])[0], total=sum(net["motor"]), target=net["motor"][k],
                arrivals=sum(b["motor_arrivals"][k] for b in net["bins"]),
                core=sum(sum(b["core"]) for b in net["bins"]),
                planes=[sum(b["planes"][p] for b in net["bins"]) for p in range(3)])


def summary(rows):
    out = statistics([(r["key"], r["actual"]["choice"], r["held"]["choice"]) for r in rows])
    for field in ("choice", "arrivals", "target", "total", "core", "planes"):
        out["changed_"+field] = sum(r["actual"][field] != r["held"][field] for r in rows)
    out["silent"] = [sum(r[m]["choice"] is None for r in rows) for m in ("actual", "held")]
    for field in ("target", "arrivals", "total"):
        out["sum_"+field] = [sum(r[m][field] for r in rows) for m in ("actual", "held")]
    return out


def replay(root, tmp):
    record = verify(root)
    folder = root/"train"
    data = read(folder/"audit-quick.json")
    meta = read(folder/"meta.json")
    require(data["manifest_sha256"] == journal.fingerprint(folder/"meta.json") and
            meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl") and
            meta["study"] == journal.fingerprint(root/"study.json"), "unverified recording")
    rows = list(journal.entries(folder))
    peak = checks = 0
    ppm, middle = tmp/"screen.ppm", tmp/"middle.nvm"
    results = []

    for run in meta["runs"]:
        binary = root/run["binary"]
        require(journal.fingerprint(binary) == record["artifacts"][run["binary"]] and
                run["binary"] == run["arm"]+"/balanced", "learning binary")
        dims = sizes(binary)
        first = run["first"]
        source = root/run["old"]
        require(journal.fingerprint(source) == run["before"], "initial state")
        for ep in range(2):
            trial = rows[first+16*ep:first+16*(ep+1)]
            start = run["tick"]+ep*512
            require(trial[0]["episode"] == run["part"]*4+ep and trial[0]["task"] == 8+ep and
                    trial[0]["slot"] == 0 and trial[0]["arm"] == run["arm"], "selection")
            # Verify the full real episode and save once after the first one.
            guard = budget(tmp, N, dims, peak)
            with process(binary, N, source, None if ep else middle, expected_tick=start) as (info, query):
                for r in trial:
                    journal.restore_frame(folder, r["sensor"], ppm)
                    require(exact(query(ppm, r["executed"]), r["net"]), "episode reproduction")
                    checks += 1
            require(info["peak"] < guard["reserve"], "resources")
            peak = max(peak, info["peak"])
            for index in range(1, 3+ep):
                before, after = trial[index-1], trial[index]
                target, = before["external"]
                require(target in TARGETS and before["role"] == after["role"] == "observe" and
                        not before["sent"] and not after["executed"] and not after["sent"] and
                        before["after"] == after["image"] and before["sensor"] != after["sensor"],
                        "missing or confounded gated action")
                guard = budget(tmp, N, dims, peak)
                with process(binary, N, source, expected_tick=start) as (info, query):
                    for r in trial[:index]:
                        journal.restore_frame(folder, r["sensor"], ppm)
                        require(exact(query(ppm, r["executed"]), r["net"]), "shared prefix")
                        checks += 1
                    # ppm still holds the exact prior image.
                    alternative = query(ppm, after["executed"])
                require(info["peak"] < guard["reserve"], "resources")
                peak = max(peak, info["peak"])
                results.append(dict(i=after["i"], key=target, arm=run["arm"], episode=after["episode"],
                                    prior=before["sensor"], current=after["sensor"],
                                    actual=motor(after["net"], target), held=motor(alternative, target)))
            if ep == 0:
                source = middle
        middle.unlink()
        print(run["arm"], run["part"], len(results), checks, peak, flush=True)
    require(len(results) == 40 and Counter(r["key"] for r in results) == Counter(dict.fromkeys(TARGETS, 8))
            and checks == 8*(32+3+6), "incomplete comparison")
    return dict(protocol="H132", manifest=data["manifest_sha256"], source=journal.fingerprint(Path(__file__)),
                original_windows_checked=checks, peak=peak, rows=results, overall=summary(results),
                arms={k: summary([r for r in results if r["arm"] == k]) for k in PROFILES})


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    memory_limit(100_000_000)
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "keep output separate")
    with TemporaryDirectory(dir=args.output.parent) as work:
        result = replay(args.archive.resolve(), Path(work))
    journal.store(args.output, result)
    print(result["overall"])
