"""Reconstruct every H120 receptor event and delivery against the H114 sensor."""
import argparse
from functools import lru_cache
import os
from pathlib import Path

from observatory import journal, sensory_audit
from .audit import require
from .letter_optics import sensor
from .pool_check import checkpoint, fanout, verify, SIDE
from .route_build import MAGIC, read


def check(root, phase):
    folder = root/phase
    meta = read(folder/"meta.json")
    digest = journal.fingerprint(folder/"journal.jsonl")
    require(meta.get("completed") and (meta["protocol"], meta["role"]) == ("H120", phase) and
            meta["hashes"]["journal.jsonl"] == digest, "incomplete or changed journal")
    fan = fanout()
    entries = iter(journal.entries(folder))
    count = 64 if phase == "train" else 9
    arms = [*MAGIC, "frozen"]
    if phase == "tests":
        arms = [k+"0" for k in MAGIC]+arms
    expected = {(arm, p) for arm in arms for p in range(2 if phase == "train" else 6)}

    @lru_cache(maxsize=256)
    def frames(image, key):
        rgb = sensor(folder, dict(image=image, sensor=key))
        return sensory_audit.features(rgb, SIDE)["gray"]

    get_start = lru_cache(maxsize=1)(checkpoint)
    reports = []
    for run in meta["runs"]:
        arm, tick = run["arm"], run["tick"]
        mode = "shift" if arm == "frozen" else arm.removesuffix("0")
        expected.remove((arm, run["part"]))
        require(run["count"] == count and run["first"] == count*len(reports), "window count")
        rows = [next(entries) for _ in range(count)]
        require(all(r["arm"] == arm for r in rows), "arm mismatch")
        initial = get_start(root/run["old"], run["before"], MAGIC[mode].encode(), tick)
        final = checkpoint(root/run["save"], run["after"], MAGIC[mode].encode(), tick+32*count)
        result = verify(rows, "mixed", tick, initial, final, fan, frames)
        reports.append(dict(arm=arm, part=run["part"], first=run["first"], tick=tick,
                            before=run["before"], after=run["after"], **result))
        print(arm, run["part"], result["planes"], result["fan"], flush=True)
    require(not expected and next(entries, None) is None, "missing or extra run")
    return dict(protocol="H120", role=phase, journal=digest, windows=len(reports)*count,
                manifest=journal.fingerprint(folder/"meta.json"), runs=reports)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("phase", choices=("train", "tests"))
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    os.umask(0o077)
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive and prior output")
    journal.store(args.output, check(args.archive.resolve(), args.phase))
