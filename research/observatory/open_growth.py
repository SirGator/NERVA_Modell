"""Cross the initial growth transient with input, tissue and rule on new offline models."""

import json
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from itertools import islice, product
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from PIL import Image

from . import journal, partitions
from .live import physical_channels

SEEDS = range(33025, 33033)
CONDITIONS = ("paired", "no_copy", "dark", "modulated", "fixed", "mixed", "layers", "local")
WINDOWS = 40


def configure(base, seed, variant):
    if variant not in CONDITIONS:
        raise ValueError("unrecognized growth condition")
    layout = base["hemispheres"].copy()
    if layout != {"sizes": [64] * 4, "bridges": 1, "tissue": {"Clusters": 4}}:
        raise ValueError("expected four groups of four clusters")
    if variant == "local":
        layout["bridges"] = 0
    if variant in ("mixed", "layers"):
        layout["tissue"] = "Mixed" if variant == "mixed" else {"Layers": 4}
    return dict(
        base,
        seed=seed,
        hemispheres=layout,
        verify=True,
        neuromodulation=variant == "modulated",
        pair_stdp=variant != "modulated",
        fixed_topology=variant == "fixed",
    )


def run_arm(config, variant, observations):
    with journal.process(config) as (header, query, _):
        partitions.check_header(config, header)
        parts = {cell: g for g, part in enumerate(header["hemispheres"]["parts"]) for cell in part}
        positions = [i for i, cell in enumerate(header["cells"]) if cell[0] in parts]
        if len(positions) != 256 or len(parts) != 256:
            raise ValueError("incomplete core measurement")
        added = []
        maximum = []
        above = []
        outcomes = []
        bridges = pruned = spikes = 0
        change = 0.0
        targets = []
        n = header["initial"]["synapses"]
        for index, (frame, black, actions, blocked) in enumerate(observations):
            feedback = variant not in ("no_copy", "dark")
            observed = query(
                journal.observation(
                    black if variant == "dark" else frame,
                    actions if feedback else [],
                    blocked if feedback else None,
                )
            )
            if observed["identical"] is not True or observed["end"] != (index + 1) * 50000:
                raise ValueError("observer or timing mismatch")
            growth = observed["growth"]
            added.append(len(growth))
            target_set = {t for _, _, t in growth}
            if len(target_set) != len(growth) or not target_set <= parts.keys():
                raise ValueError("multiple or non-core growth targets")
            targets.append(target_set)
            bridges += sum(parts[s] != parts[t] for _, s, t in growth)
            pruned += len(observed["pruned"])
            if observed["synapses"] != n + sum(added) - pruned:
                raise ValueError("invalid synapse balance")
            drive = [observed["state"][i][3] for i in positions]
            maximum.append(max(drive))
            above.append(sum(d > 0.5 for d in drive))
            spikes += observed["spikes"]
            change += observed["movement"]
            outcomes.append(physical_channels("desktop-peak", header["keys"], observed))
        if len(added) != WINDOWS:
            raise ValueError("incomplete exposure")
        return {
            "initial": n,
            "new": sum(added),
            "lost": pruned,
            "early": added[:8],
            "later": sum(added[8:]),
            "four_per_target": len(set.intersection(*targets[1:8:2])),
            "new_bridges": bridges,
            "max_drive_400ms": maximum[7],
            "above_at_400ms": above[7],
            "max_drive_2s": maximum[-1],
            "spikes": spikes,
            "movement": change,
            "actions": outcomes,
        }


def compare(panel):
    if {r["initial"] for r in panel.values()} != {2783}:
        raise ValueError("initial number of connections changed")
    baseline = panel["paired"]["actions"]
    for result in panel.values():
        actions = result.pop("actions")
        result["different_actions"] = sum(x != y for x, y in zip(actions, baseline, strict=True))
    return panel


def study(source, workers):
    meta = journal.validated(source)
    if meta["binary"] != journal.fingerprint() or not meta["config"]["plastic"]:
        raise ValueError("expected the observer of the learning line")
    with TemporaryDirectory() as tmp:
        black = Path(tmp) / "blank.ppm"
        inputs = []
        for i, row in enumerate(islice(journal.entries(source), WINDOWS)):
            frame = Path(tmp) / f"{i}.ppm"
            journal.restore_frame(source, row["image"], frame)
            if i == 0:
                with Image.open(frame) as img:
                    Image.new("RGB", img.size).save(black)
            inputs.append((frame, black, row["executed"], row["blocked_feedback"]))

        def one(case):
            seed, variant = case
            return run_arm(configure(meta["config"], seed, variant), variant, inputs)

        cases = list(product(SEEDS, CONDITIONS))
        panels = {s: {} for s in SEEDS}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for (s, kind), res in zip(cases, pool.map(one, cases), strict=True):
                panels[s][kind] = res
        return {
            "framework": meta["framework_revision"],
            "binary": meta["binary"],
            "journal": meta["journal_sha256"],
            "windows": WINDOWS,
            "starts": {str(s): compare(p) for s, p in panels.items()},
        }


def summary(report):
    for name in CONDITIONS:
        values = [x[name] for x in report["starts"].values()]
        print(
            name,
            {
                k: round(mean(v[k] for v in values), 4)
                for k in (
                    "new",
                    "lost",
                    "four_per_target",
                    "later",
                    "new_bridges",
                    "max_drive_400ms",
                    "max_drive_2s",
                    "spikes",
                    "different_actions",
                )
            },
        )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    report = study(args.source, args.workers)
    with args.out.open("x") as f:
        json.dump(report, f, sort_keys=True, allow_nan=False, indent=2)
        f.write("\n")
    summary(report)
