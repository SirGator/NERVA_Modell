"""Replay all 96 locally rasterized images against each archived sensory circuit."""

from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, product
from pathlib import Path

from sensory_organization.audit_alignment import Spatial
from sensory_organization.inputs import TEST, TRAIN
from sensory_organization.trials import read

from .cohort import records
from .glyph_inputs import inputs
from .spatial import measure

VIEWS = TRAIN + TEST[1:]
SYMBOLS = "adklotvbenpqszuf"
LAYOUTS = ("legacy", "single", "broad", "focal", "paired")


def audit(rows, x):
    seen = set(product(LAYOUTS, VIEWS))
    counts = Counter()
    for row in rows:
        meta = row["description"]
        v, k = VIEWS[meta["seed"]], meta["name"]
        seen.remove((k, v))
        (record,) = row["records"]
        z = record["response"]
        if z["settings"].get("spatial", "legacy") != k or z["exposure"]:
            raise ValueError("unexpected projection or training")
        sim = Spatial(z, z["settings"])
        sim.check_weights(z["weights"])
        for letter, trace in zip(SYMBOLS + "-a", z["tests"], strict=True):
            image = [] if letter == "-" else inputs()[v][letter]
            sim.frame(image, trace, False, electrodes=lambda p, w, layout=k: measure(p, layout, w))
            if trace["cue"] != ([] if letter == "-" else x["banks"][k][v][letter]):
                raise ValueError("different electrode addresses")
        counts.update(sim.counts)
    if seen:
        raise ValueError("missing layouts")
    for k in LAYOUTS:
        book = x["banks"][k]
        values = x["means"][k]
        if values["sizes"] != [24] or any(
            len(row) != 24 for v in VIEWS for row in book[v].values()
        ):
            raise ValueError("incomplete measurement")
        pairs = {
            (v, a, b)
            for v in VIEWS
            for a, b in combinations(SYMBOLS, 2)
            if book[v][a] == book[v][b]
        }
        earlier = {
            (v, a, t, b)
            for v, a, t, b in product(TEST[1:], SYMBOLS, TRAIN, SYMBOLS)
            if book[v][a] == book[t][b]
        }
        if pairs != set(map(tuple, values["collisions"])) or earlier != set(
            map(tuple, values["repeats"])
        ):
            raise ValueError("unreported collisions or repetitions")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates)))
