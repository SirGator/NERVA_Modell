"""Exploratory follow-up on the switch/coverage discrepancy after 6000 ticks."""

import argparse
import json
from itertools import pairwise
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from baby0.state import load
from ndm_late.study import ACTIONS
from neural_scaling import runner
from selectivity.tables import write

from .analysis import check
from .desktop import sessions, summarize
from .observe import probe, supported
from .study import HERE


def capture(root):
    results = {}
    for name, *_, limit in sessions():
        source = root / name
        pair = load(source / "current.json")
        check(pair["step"] == limit, "expected the first committed pair")
        results[name] = probe(source, root / "ndm_probe", pair)
    return results


def analyze(bundle, probes):
    summarize(bundle)
    branches, output, windows = [], [], []
    for name, seed, sensor, arm, limit in sessions():
        raw = bundle[name]
        rows = [json.loads(line) for line in raw["lines"]]
        live = [r for r in rows if r["kind"] == "live"]
        p = probes[name]
        check(
            p["journal"] == raw["digest"] and p["sha256"] == rows[-1]["model"],
            "probe mismatch",
        )
        native = p["result"]
        check(
            native["at"] == limit * 100000
            and native["edges"] == live[-1]["result"]["edges"],
            "probe graph",
        )
        for i, k in enumerate(ACTIONS):
            branches.append(
                {
                    "seed": seed,
                    "sensor": sensor,
                    "arm": arm,
                    "step": limit,
                    "channel": k,
                    "responses": len(native["motor"][i]),
                    "cut": len(native["cut"][i]),
                    "sham": len(native["sham"][i]),
                    "supported": int(supported(native, i)),
                }
            )
        if limit != 6000:
            continue
        seen = set()
        for start in range(0, 6000, 1000):
            group = live[start : start + 1000]
            images = {v["after"] for v in group}
            windows.append(
                {
                    "arm": arm,
                    "start": start + 1,
                    "distinct": len(images),
                    "new": len(images - seen),
                    "saved_notes": sum(
                        t["event"].get("click") == "write" and t["event"]["used"]
                        for t in group
                    ),
                    "changes": sum(t["result"]["changes"] for t in group),
                    "growth": sum(t["result"]["growth"] for t in group),
                }
            )
            seen.update(images)
        for start, stop in [(0, 600), (600, 6000)]:
            # Associate each command with the residual on the NEXT observation.
            for k in ACTIONS:
                pairs = [
                    (v, w)
                    for v, w in pairwise(live)
                    if start < v["step"] <= stop and v["applied"] == k
                ]
                if not pairs:
                    continue
                output.append(
                    {
                        "arm": arm,
                        "start": start + 1,
                        "last_command": min(stop, 5999),
                        "command": k,
                        "paired": len(pairs),
                        "same_image": sum(not v["changed"] for v, w in pairs),
                        "blocked": sum(v["blocked"] for v, w in pairs),
                        "repeated": sum(w["applied"] == k for v, w in pairs),
                        "mean_missing": mean(
                            w["result"]["response"]["missing"] for v, w in pairs
                        ),
                        "mean_novel": mean(
                            w["result"]["response"]["novel"] for v, w in pairs
                        ),
                    }
                )
    return {"branches": branches, "residuals": output, "windows": windows}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--capture", type=Path)
    p.add_argument("--output", type=Path, default=HERE / "results")
    args = p.parse_args()
    file = args.output / "graph_probes.json.gz"
    if args.capture:
        check(not file.exists(), "archive exists")
        runner.save(file, capture(args.capture))
    tables = analyze(runner.load(args.output / "desktop.json.gz"), runner.load(file))
    with TemporaryDirectory() as d:
        for name, rows in tables.items():
            dest = args.output / (name + ".csv")
            temp = Path(d) / dest.name
            write(temp, rows)
            if args.capture:
                dest.write_bytes(temp.read_bytes())
            check(dest.read_bytes() == temp.read_bytes(), name)
    print("Validated twelve graph assays and lagged response tables")
