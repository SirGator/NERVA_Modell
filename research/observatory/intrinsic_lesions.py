"""Measure single and joint contact blocks in paired, frozen C and E models."""

import argparse
import json
import os
import subprocess
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_model.build import INTRINSIC_REVISION

from . import journal

BINARY = Path("target/intrinsic-lesions/release/examples/intrinsic_lesions")
T = 32


def panel(root, summary, work):
    stage2 = root / "guarded/segment-0002"
    source = journal.validated(stage2)
    if summary["journal"] != source["journal_sha256"]:
        raise ValueError("different training journal")
    if summary["seed"] is None:
        if (
            summary["offset"] != source["native"]["offset"]
            or summary["expected"] != source["native"]["sha256"]
            or summary["hashes"]["intact"] != summary["expected"]
        ):
            raise ValueError("incomplete or different second segment")
        folder, begin = root / "guarded/segment-0003", 0
        meta = journal.validated(folder)
        if meta["parent_hash"] != journal.fingerprint(stage2 / "meta.json"):
            raise ValueError("wrong continuation")
        previous = source["native"]
        pending, blocked = previous["last_sent"], previous.get("last_blocked_motion")
    else:
        folder, begin, meta = stage2, 1000, source
        if summary["offset"] != begin or summary["from"] != 0:
            raise ValueError("wrong early checkpoint")
        previous = next(islice(journal.entries(folder), begin - 1, None))
        pending, blocked = previous["sent"], previous.get("blocked_motion")
    frames = {}
    inputs = []
    for row in islice(journal.entries(folder), begin, begin + T):
        if row["executed"] != pending or row.get("blocked_feedback") != blocked:
            raise ValueError("feedback discontinuity")
        pending, blocked = row["sent"], row.get("blocked_motion")
        image = row["image"]
        if image not in frames:
            frames[image] = work / f"{len(frames)}.ppm"
            journal.restore_frame(folder, image, frames[image])
        inputs.append(
            journal.observation(frames[image], row["executed"], row.get("blocked_feedback"))
        )
    if len(inputs) != T:
        raise ValueError("incomplete panel")
    return (
        inputs,
        meta["config"].get("blocked_motion_inhibition"),
        {"journal": meta["journal_sha256"], "begin": begin, "distinct_images": len(frames)},
    )


def execute(root, checkpoint, output):
    if output.exists() or any(
        output.resolve().is_relative_to(p.resolve()) for p in (root, checkpoint)
    ):
        raise ValueError("choose a new output outside the recorded trajectory and checkpoint")
    summary = json.loads((checkpoint / "summary.json").read_text())
    initial = summary["initial"]
    if initial["C"] != initial["E"] or any(
        b["arms"]["C"]["structure"]["weights"] != initial["C"]["weights"]
        or b["arms"]["C"]["changes"]
        or any(b["arms"][k]["formed"] or b["arms"][k]["removed"] for k in ("C", "E"))
        for b in summary["blocks"]
    ):
        raise ValueError("not a fixed-topology pair with unchanged C weights")
    models = {k: checkpoint / k / "model.nvm" for k in ("C", "E")}
    hashes = {k: journal.fingerprint(p) for k, p in models.items()}
    if summary["framework"] != INTRINSIC_REVISION or any(
        summary["hashes"][k] != v for k, v in hashes.items()
    ):
        raise ValueError("unverified models")
    seed = summary["seed"] if summary["seed"] is not None else 33024
    binary_hash = journal.fingerprint(BINARY)
    with TemporaryDirectory() as work:
        inputs, inhibition, provenance = panel(root, summary, Path(work))
        request = {
            "seed": seed,
            "offset": summary["offset"],
            "c": str(models["C"]),
            "e": str(models["E"]),
            "inhibition": inhibition,
            "inputs": inputs,
        }
        raw = subprocess.check_output([BINARY], input=journal.compact(request), text=True)
    data = json.loads(raw)
    if (
        data["framework"] != INTRINSIC_REVISION
        or journal.fingerprint(BINARY) != binary_hash
        or hashes != {k: journal.fingerprint(p) for k, p in models.items()}
        or data["windows"] != T
        or data["n_core"] != summary["initial"]["C"]["contacts"][1:3]
    ):
        raise ValueError("unmatched inventory, binary or checkpoint")
    data.update(
        seed=seed, offset=summary["offset"], hashes=hashes, panel=provenance, binary=binary_hash
    )
    summarize(data)
    with output.open("x") as stream:
        stream.write(journal.compact(data))


def metrics(trials, layer, mode):
    tags = ("c", "e", "old", "restore")
    totals = [sum(t[mode][k][layer]["l1"] for t in trials) for k in tags]
    for t in trials:
        if any(t["local"][k][layer]["first"] != t["persistent"][k][layer]["first"] for k in tags):
            raise ValueError("two identical first windows differ")
        _, e, old, restore = (t[mode][k][layer]["l1"] for k in tags)
        if not abs(e - old) <= restore <= e + old:
            raise ValueError("distances violate triangle inequality")
    return totals


def summarize(data):
    print("seed", data["seed"], "decrease/equal/increase", data["direction"])
    seen = set()
    for group in data["groups"]:
        if not group["n"]:
            continue
        sign = "inh" if group["inh"] else "exc"
        print(sign, "+" if group["up"] else "-", group["n"])
        for arm in ("tail", "matched"):
            rows = group[arm]["singles"]
            trials = [r["trial"] for r in rows]
            ids = {x["edge"]["id"] for x in rows}
            if len(ids) != group["n"] or ids & seen:
                raise ValueError("overlapping or incomplete groups")
            seen.update(ids)
            print(arm, "sum of weight changes", round(sum(x["edge"]["change"] for x in rows), 6))
            for mode in ("local", "persistent"):
                for layer in ("core", "motor"):
                    singles = metrics(trials, layer, mode)
                    both = metrics([group[arm]["joint"]], layer, mode)
                    print(mode, layer, "C/E/old/restore", singles, "joint", both)


def comparison(reports):
    """Combine contacts descriptively. Preserve direction and intervention duration."""
    reports = list(reports)
    if not reports or len({d["seed"] for d in reports}) != len(reports):
        raise ValueError("need distinct seeds")
    if len({(d["offset"], d["panel"]["journal"], d["panel"]["begin"]) for d in reports}) != 1:
        raise ValueError("avoid pooling different histories")
    result = {}
    for up in (True, False):
        groups = [g for d in reports for g in d["groups"] if g["n"] and g["up"] == up]
        if not groups:
            continue
        arms = {k: [x for g in groups for x in g[k]["singles"]] for k in ("tail", "matched")}
        n = len(arms["tail"])
        part = {"n": n}
        for variable in ("c", "source_c"):
            part["mean_abs_gap_" + variable] = (
                sum(
                    abs(x["edge"][variable] - y["edge"][variable])
                    for x, y in zip(arms["tail"], arms["matched"], strict=True)
                )
                / n
            )
        for arm, rows in arms.items():
            part[arm] = {}
            for mode in ("local", "persistent"):
                for layer in ("core", "motor"):
                    effects = []
                    for row in rows:
                        trial = row["trial"][mode]
                        effects.append(trial["e"][layer]["l1"] - trial["old"][layer]["l1"])
                    part[arm][mode + "_" + layer] = {
                        "larger": sum(d > 0 for d in effects),
                        "same": effects.count(0),
                        "smaller": sum(d < 0 for d in effects),
                        "sum": sum(effects),
                        "largest": max(effects),
                    }
        result["increase" if up else "decrease"] = part
    return result


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("output", type=Path)
    execute(**vars(parser.parse_args()))
