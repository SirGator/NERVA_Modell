"""Check that changing the event integration path preserves a fixed offline probe."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
import time

from . import journal, probes


def run(base, novel, original, target):
    os.umask(0o077)
    if target.exists():
        raise FileExistsError(target)
    report = dict(before=journal.fingerprint(original), after=journal.fingerprint(probes.BINARY), seeds=[])
    with tempfile.TemporaryDirectory() as tmp:
        req, _, meta = probes.prepare(Path(tmp), base, novel)
        for seed in range(42, 45):
            cfg = dict(meta["config"], architecture="hippocampal", verify=False, seed=seed, pair_stdp=False)
            # Omit the new optional field when replaying with a previous binary.
            del cfg["pair_stdp"]
            data = journal.compact(dict(req, history=req["history"][:4], stimuli=req["stimuli"][:2],
                                        checkpoints=[4], horizon=1, regions=False, settings=cfg))
            results = []
            trial = dict(seed=seed)
            order = [("original", original), ("optimized", probes.BINARY)]
            for label, binary in order[::1 if seed % 2 == 0 else -1]:
                started = time.monotonic()
                result = subprocess.check_output([binary], text=True, input=data)
                trial[label] = time.monotonic()-started
                results.append(result)
            if results[0] != results[1]:
                raise ValueError("paired output changed")
            trial["identical"] = True
            report["seeds"].append(trial)
            print(trial, flush=True)
            journal.store(target, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("novel", type=Path)
    parser.add_argument("original", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    run(args.folder, args.novel, args.original, args.target)
