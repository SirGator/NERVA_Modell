"""Exploratory paired still-image control. No guest, prompts, target keys or task labels."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile

import numpy as np

from . import delay_pixels, journal, rate_audit, rest_test, sensory_audit, social_test


def simulate(meta, parent, path):
    row = next(journal.entries(path))
    model = journal.native_input(parent, meta)
    config = dict(meta["config"], bare=True, verify=False)
    trace, counts = [], []
    with tempfile.TemporaryDirectory() as work, journal.process(config, load_model=model) as (head, query, _):
        # The bare observer omits the header. Check against the original
        # first observation as well as the prevalidated native checkpoint.
        frame = Path(work)/"input.ppm"
        journal.restore_frame(path, row["image"], frame)
        previous = meta["native"]["last_sent"]
        if row["executed"] != previous:
            raise ValueError("wrong first motor copy")
        for step in range(24):
            result = query(dict(frame=str(frame), feedback=previous))
            if not step and any(row[k] != result[k] for k in ("start", "end", "keys", "motor")):
                raise ValueError("the live first step must reproduce exactly")
            previous = result["keys"]
            trace.append((previous or ["-"])[0])
            counts.append(result["motor"])
    return dict(image=row["image"], trace="".join(trace), motor=counts)


def compare(paths):
    if len(paths) != 2 or paths[0].resolve() == paths[1].resolve():
        raise ValueError("supply two different recordings")
    test = journal.validated(paths[0])
    parent = Path(test["parent"])
    original = journal.validated(parent)
    meta, tests = social_test.source(paths, original["social"]["arm"])
    if (meta["config"]["resolution"] != 64 or meta["config"]["rgb"] or meta["config"]["coding"] != "poisson"
            or any(t["parent_hash"] != journal.fingerprint(parent/"meta.json") or t["act_every"] != 1
                   or t["mode"] != "tap" or t["observations"] != 24 for t in tests)):
        raise ValueError("wrong experimental configuration")
    pair = [np.asarray(rate_audit.frame(p, next(journal.entries(p))["image"])) for p in paths]
    stats = delay_pixels.differences(*pair, rest_test.GLYPH)
    if stats["outside_roi"] or not stats["inside_roi"]:
        raise ValueError("cannot attribute a difference to one character cell")
    bounds = {}
    for n in (32, 64, 128, 256):
        rates = tuple(sensory_audit.features(f, n)["gray"]*np.float32(120) for f in pair)
        series = delay_pixels.prefix_bounds([rates]*24)
        bounds[n] = [series[i] for i in (0, 7, 23)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = pool.map(lambda p: simulate(meta, parent, p), paths)
    return dict(source=parent.name, checkpoint=meta["native"]["sha256"], difference=stats,
                bounds=bounds, stills=[a, b], first_motor=rest_test.first_change(a["motor"], b["motor"]),
                first_action=rest_test.first_change(a["trace"], b["trace"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path, nargs=2)
    print(json.dumps(compare(parser.parse_args().paths), indent=2, allow_nan=False))
