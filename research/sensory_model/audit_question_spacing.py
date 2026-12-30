"""Reconstruct the shuffled visual sequence and verify every demonstration independently."""

import random
from argparse import ArgumentParser
from collections import Counter
from functools import partial
from itertools import product
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal, observed
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_glyph_roles import banks
from .audit_question_confirmation import check
from .audit_question_layout import ROOT
from .audit_question_memory import outcome, reference
from .audit_selectivity import sequence
from .cohort import records

SEEDS = range(31300, 31303)
PROFILES = ("source", "reverse")
BLOCKS = ("short", "long", *(f"{k}{n}" for k, n in product(("old", "new"), (1, 4, 12, 24, 48, 96))))


def plan(label):
    if label == "short":
        return "SSNNNN", None
    if label == "long":
        return "SSNNNNNN", None
    return "SSNNNNSS", int(label[3:]) * (-1 if label.startswith("old") else 1)


def shuffled(label, seed):
    sequence, step = plan(label)
    gen = random.Random(f"selection/{seed}")
    order = []
    for c in sequence:
        indices = list(range(144, 192))
        gen.shuffle(indices)
        order.extend((c == "N", i) for i in indices)
    if step is not None:
        # Assign an independent time to each stream item. Within a batch
        # of equal times the chosen stream takes all earlier positions.
        rank = lambda i: (i % 96 // abs(step), (i < 96) ^ (step > 0), i)
        order[192:] = [order[192 + i] for i in sorted(range(192), key=rank)]
    return order


def practice(label, seed, outputs, primary, other, ports, *, paired=False):
    expected = shuffled(label, seed)
    for w, result in enumerate(outputs):
        for (new, j), row in zip(expected, result["training"], strict=True):
            stimulus, slots, question = (other if new else primary)[j]
            key = slots[w ^ new ^ (question == "g")]
            events = observed(row)
            target = 0 if key is None else 255 << (8 * ports[key])
            if (
                sequence(events, paired) != stimulus
                or (events.get(6201, 0) >> 128) & 0xFFFFFFFF != target
            ):
                raise ValueError("different order, stimulus or teacher")
    return len(expected)


def verify_entry(row, expected, glyphs, totals):
    meta = row["description"]
    spec, n, k = meta["spec"], meta["seed"], meta["name"]
    rate, order, label = k.split("-")
    program, spacing = plan(label)
    gain = {"gate": 240, "prediction": 15, "scale": 0.5} if rate == "reverse" else None
    check("physical", True, 166.4, "selected", spec | {"program": "SSNNNN"})
    if (
        spec["layout"] != "legacy"
        or spec["flip"] != (order == "flip")
        or spec["program"] != program
        or spec.get("spacing") != spacing
        or spec["config"].get("slow") != gain
    ):
        raise ValueError("different repetition interval or rank")
    book = glyphs
    if order == "flip":
        book = {(v, {"w": "g", "g": "w"}.get(c, c)): b for (v, c), b in glyphs.items()}
    results = [m["response"] for m in row["records"]]
    if any(z["seed"] != n or not same_config(z["timed_visual"], spec["config"]) for z in results):
        raise ValueError("different circuit")
    value = reference(results, n, "physical", book, totals, practice=partial(practice, label))
    if value != expected:
        raise ValueError("different old, new or joint outcomes")


def audit(rows, x, raster, *, seeds=SEEDS, profiles=PROFILES, blocks=BLOCKS):
    glyphs = banks(raster)["adklotv", "legacy"]
    names = {
        f"{k}-{order}-{label}"
        for k, order, label in product(profiles, ("original", "flip"), blocks)
    }
    needed = set(product(seeds, names))
    if (
        set(x["means"]) != names
        or set(x["starts"]) != set(map(str, seeds))
        or any(set(items) != names for items in x["starts"].values())
    ):
        raise ValueError("incomplete evidence")
    totals = Counter()
    for row in rows:
        meta = row["description"]
        n, k = meta["seed"], meta["name"]
        needed.remove((n, k))
        verify_entry(row, x["starts"][str(n)][k], glyphs, totals)
    if needed:
        raise ValueError("missing intervention")
    for k in names:
        values = [outcome(x["starts"][str(n)][k]) for n in seeds]
        assert_equal(x["means"][k], {f: mean(r[f] for r in values) for f in values[0]})
    return dict(totals)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--signals", type=Path, default=ROOT / "glyph-field.jsonl.xz")
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates), records(args.signals)))
