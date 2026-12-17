"""Audit raw evidence references, stimulus transfer and position-dependent stability."""

import argparse
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture as c, export
from ..transition_bank import verify as bank

ORDERS = c.bank.ORDERS


def check_inputs(bundle):
    info = c.specification() | export.sources()
    require(all(bundle.get(k) == v for k, v in info.items()), "unregistered transfer inputs")
    require(tuple(s["order"] for s in bundle["sessions"]) == ORDERS, "changed acquisition order")
    pairs = {(r["before"], r["after"]) for s in bundle["sessions"] for r in export.original.history(s)}
    effects = {tuple(e["pair"]): e for e in bundle["phasic"]}
    require(len(effects) == len(bundle["phasic"]) and set(effects) == pairs, "unobserved or missing effect")
    for effect in effects.values():
        for channel in ("old", "pulse"):
            c.bank.optics.packets(effect[channel], 64)
    for field, count in bank.FIELDS.items():
        require(set(bundle[field]) == set().union(*pairs), "missing or extra tonic images")
        for digest, code in bundle[field].items():
            require(len(bytes.fromhex(digest)) == 32, "invalid image hash")
            c.bank.optics.packets(code, count)
    return effects


def prior_images():
    horizontal = runner.load(c.HORIZONTAL)
    old = defaultdict(set)
    for session in horizontal["sessions"]:
        if session["scene"] == "mirror":
            for row in session["rows"]:
                for when in ("before", "after"):
                    old[row[when + "_pose"], 0].add(row[when])
    require(set(old) == {(x, 0) for x in range(-2, 3)}, "incomplete earlier horizontal reference")
    return horizontal, old


def representations(dataset, images, name):
    return {tuple(map(tuple, dataset[name][digest])) for digest in images}


def pose_table(bundle, views):
    base = runner.load(c.bank.ARCHIVE)
    prior, horizontal = prior_images()
    original = {name: representations(base, base[name], name) for name in bank.FIELDS}
    output = []
    for order, observed in views.items():
        require(set(observed) == set(c.bank.POSES), "incomplete positions")
        for (x, y), images in sorted(observed.items()):
            previous = horizontal.get((x, y))
            row = {"order": order, "x": x, "y": y, "rgb": len(images),
                   "rgb_in_base": int(bool(set(base["coarse"]) & images)),
                   "rgb_in_horizontal": None if previous is None else int(bool(images & previous))}
            for name in bank.FIELDS:
                timed = representations(bundle, images, name)
                row.update({name + "_" + key: value for key, value in bank.coding(bundle[name], images).items()})
                row[name + "_in_base"] = int(bool(timed & original[name]))
                row[name + "_in_horizontal"] = (None if previous is None else
                                               int(bool(timed & representations(prior, previous, name))))
            output.append(row)
    return output


def evaluate(bundle):
    effects = check_inputs(bundle)
    records, lookups = [], []
    views = {name: defaultdict(set) for name in (*ORDERS, "pooled")}
    for session, pixels in zip(bundle["sessions"], bundle["pixels"], strict=True):
        current = views[session["order"]]
        steps, lookup = bank.one_lap(bundle, session, pixels, effects, current)
        records.extend(steps)
        lookups.append(lookup)
        for position, images in current.items():
            views["pooled"][position].update(images)
    paired = bank.align(bundle, effects, lookups)
    poses = pose_table(bundle, views)
    pooled = [r for r in poses if r["order"] == "pooled"]
    stable = {name: {k: sum(int(r[k] == 1) for r in poses if r["order"] == name)
                     for k in ("rgb", "coarse_timed", "coarse_support", "stimuli_timed", "stimuli_support")}
              for name in views}
    stats = bank.groups(records)
    stats.update({"poses": len(pooled), "keys": sum(r["key"] != "wait" for r in records),
                  "distinct_images": len(bundle["coarse"]), "distinct_pairs": len(effects),
                  "revisits": sum(r["revisit"] for r in records),
                  "repeat_drift": sum(r["repeat_pixels"] > 0 for r in records),
                  "max_repeat_pixels": max(r["repeat_pixels"] for r in records),
                  "max_repeat_channel": max(r["repeat_channel"] for r in records),
                  "distinct_codes": {k: bank.coding(bundle[k], bundle[k]) for k in bank.FIELDS},
                  "stable_poses": stable["pooled"], "stable_per_order": stable,
                  "overlap": {k: sum(r[k] or 0 for r in pooled) for k in pooled[0] if "_in_" in k},
                  "matched": {kind: {col: sum(r[col] for r in paired if r["kind"] == kind)
                                     for col in ("different_prior_key", "same_rgb", "before_rgb", "after_rgb",
                                                 "tonic8", "tonic32", "old", "pulse")} for kind in bank.KINDS}})
    stats["optical_gate"] = all(r["optical"] for r in records)
    stats["phasic_gate"] = all(bool(r["pulse"]) == (r["kind"] == "move") for r in records)
    stats["fixed_coarse_transitions"] = stable["pooled"]["coarse_timed"] == 25 and all(
        r["pulse"] and r["tonic8"] for r in paired)
    return {"steps.csv": records, "comparisons.csv": paired, "poses.csv": poses}, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    args = parser.parse_args()
    outputs, stats = evaluate(runner.load(c.ARCHIVE))
    result = c.RESULTS / "summary.json"
    if args.command == "write":
        require(not result.exists(), "preserve prior results")
        runner.save(result, stats)
        for name, rows in outputs.items():
            write(c.RESULTS / name, rows)
    require(runner.load(result) == stats, "changed summary")
    with TemporaryDirectory() as work:
        for name, rows in outputs.items():
            path = Path(work) / name
            write(path, rows)
            require(path.read_bytes() == (c.RESULTS / name).read_bytes(), "changed table")
    print(stats)


if __name__ == "__main__":
    main()
