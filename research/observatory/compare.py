"""Matched-input controls. The guest is not running on the counterfactual path."""
import argparse
import gzip
from collections import Counter
import json
from pathlib import Path
import random
import statistics
import time

from . import journal


def summarize(rows, original):
    def group(indices):
        counts = Counter("+".join(rows[i]["keys"]) or "idle" for i in indices)
        return dict(n=len(indices), counts=counts, changed=sum(
            rows[i]["keys"] != original[i]["keys"] for i in indices),
            matched_motor=sum(
                rows[i].get("motor") == original[i]["motor"] for i in indices))
    result = group(range(len(rows)))
    result["by_phase"] = [group([i for i, row in enumerate(original) if row["phase"] == phase])
                          for phase in sorted({r["phase"] for r in original})]
    return result


def compare(folder, target, settings, *, limit=None):
    if target.exists():
        raise FileExistsError(target)
    target.mkdir()
    meta = json.loads((folder / "meta.json").read_text())
    if meta["binary"] != journal.fingerprint() or meta["parent"]:
        raise ValueError("use the original binary and an initial journal")
    original = list(journal.entries(folder))[:limit]
    results = {}
    for tag, overrides in settings.items():
        current = dict(meta["config"], bare=True, verify=False)
        current.update(overrides)
        control = []
        start = time.monotonic()
        with journal.process(current) as (_, query, pid):
            for _, observed in journal.replay(folder, query, limit=limit, substitute=True):
                control.append(observed)
        summary = summarize(control, original)
        summary.update(wall_seconds=time.monotonic() - start, settings=current,
                       median_model_us=statistics.median(c["model_us"] for c in control))
        journal.store(target / (tag + ".json.gz"), control)
        results[tag] = summary
        journal.store(target / "report.json", results)
        print(tag, summary["counts"], summary["changed"], flush=True)
    keys = list(json.loads(gzip.decompress((folder/"header.json.gz").read_bytes()))["keys"])
    for seed in [42, 43, 44]:
        rng = random.Random(seed)
        # Match the locations of silent windows, uniformly sample a physical
        # channel for each active decision. This control does not drive the VM.
        random_rows = [dict(keys=[rng.choice(keys)] if r["keys"] else []) for r in original]
        results["random_" + str(seed)] = summarize(random_rows, original)
    journal.store(target / "report.json", results)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    compare(args.folder, args.target, {
        "original": {}, "observed": dict(bare=False), "static": dict(plastic=False),
        "disconnected": dict(feedback=False), "seed43": dict(seed=43), "seed44": dict(seed=44),
    }, limit=args.limit)
