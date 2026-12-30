"""Cross the initial growth transient with input, tissue and rule on new offline models."""

import json
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import chain, islice, product, repeat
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


def run_arm(config, variant, observations, *, delay=None):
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
        if delay is not None:
            if variant != "no_copy" or delay not in (0, 20, 40):
                raise ValueError("unexpected first-image schedule")
            blank = observations[0][1]
            observations = chain(repeat((blank, blank, [], None), delay), observations)
        counts = Counter()
        fifth = []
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
            if delay is not None:
                residuals = dict(
                    zip((header["cells"][i][0] for i in positions), drive, strict=True)
                )
                counts.update(target_set)
                # After the fifth debit D = 2.5 + C - 5/2 = C.
                fifth.extend(residuals[t] for t in target_set if counts[t] == 5)
            maximum.append(max(drive))
            above.append(sum(d > 0.5 for d in drive))
            spikes += observed["spikes"]
            change += observed["movement"]
            outcomes.append(physical_channels("desktop-peak", header["keys"], observed))
        if len(added) != WINDOWS + (delay or 0):
            raise ValueError("incomplete exposure")
        if delay is not None:
            if n != 2783:
                raise ValueError("initial number of connections changed")
            return {
                "delay_windows": delay,
                "during_dark": sum(added[:delay]),
                "first_six_deadlines": added[delay + 1 : delay + 12 : 2],
                "new": sum(added),
                "lost": pruned,
                "per_cell": {
                    str(k): v for k, v in sorted(Counter(counts[t] for t in parts).items())
                },
                "fifth": len(fifth),
                "lowest_fifth_residual": min(fifth, default=None),
                "spikes": spikes,
            }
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


def study(source, workers, *, onset=False):
    meta = journal.validated(source)
    if meta["binary"] != journal.fingerprint() or not meta["config"]["plastic"]:
        raise ValueError("expected the observer of the learning line")
    with TemporaryDirectory() as tmp:
        black = Path(tmp) / "blank.ppm"
        inputs = []
        rows = journal.entries(source)
        if onset:
            rows = (row for row in rows if row["phase"] == 1 and row["app"] == "mousepad")
        for i, row in enumerate(islice(rows, WINDOWS)):
            frame = Path(tmp) / f"{i}.ppm"
            journal.restore_frame(source, row["image"], frame)
            if i == 0:
                with Image.open(frame) as img:
                    Image.new("RGB", img.size).save(black)
            inputs.append((frame, black, row["executed"], row["blocked_feedback"]))

        if len(inputs) != WINDOWS:
            raise ValueError("incomplete source")

        def one(case):
            seed, variant = case
            if onset:
                return run_arm(
                    configure(meta["config"], seed, "no_copy"),
                    "no_copy",
                    inputs,
                    delay=int(variant),
                )
            return run_arm(configure(meta["config"], seed, variant), variant, inputs)

        seeds, variants = (range(33033, 33041), ("0", "20", "40")) if onset else (SEEDS, CONDITIONS)
        cases = list(product(seeds, variants))
        panels = {s: {} for s in seeds}
        with ThreadPoolExecutor(max_workers=workers) as pool:
            for (s, kind), res in zip(cases, pool.map(one, cases), strict=True):
                panels[s][kind] = res
        return {
            "framework": meta["framework_revision"],
            "binary": meta["binary"],
            "journal": meta["journal_sha256"],
            "windows": WINDOWS,
            "starts": {str(s): p if onset else compare(p) for s, p in panels.items()},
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
    parser.add_argument(
        "--onset", action="store_true", help="vary the dark interval before unseen Mousepad images"
    )
    args = parser.parse_args()
    report = study(args.source, args.workers, onset=args.onset)
    with args.out.open("x") as f:
        json.dump(report, f, sort_keys=True, allow_nan=False, indent=2)
        f.write("\n")
    if args.onset:
        for seed, arms in report["starts"].items():
            print(seed, [arms[d]["fifth"] for d in ("0", "20", "40")])
    else:
        summary(report)
