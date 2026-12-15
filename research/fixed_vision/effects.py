"""Prespecified paired comparisons with independently resampled seed and glyph-pair axes."""

import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import numpy as np

from neural_scaling import runner as lab
from neural_scaling.fit_models import crossed, indices
from selectivity.tables import write

from .analysis import LAYERS, require
from .study import VIEWS


def rows(path):
    with gzip.open(path, "rt") as stream:
        yield from csv.DictReader(stream)


def interval(delta):
    a, b = indices(delta.shape, 4000, 7907)
    values = delta[a[:, :, None], b[:, None, :]].mean(axis=(1, 2))
    lo, hi = np.quantile(values, [0.025, 0.975])
    return {"delta": float(delta.mean()), "lo": float(lo), "hi": float(hi)}


def report(root):
    group = defaultdict(list)
    for r in rows(root / "trials.csv.gz"):
        group[
            (
                int(r["divisor"]),
                int(r.get("dose", 1)),
                r["layout"],
                r["arm"],
                r["phase"],
                r["view"],
                r["layer"],
            )
        ].append(r)
    counts, effects, novel, gates = [], [], [], {}
    for key, block in group.items():
        d, dose, layout, arm, phase, view, layer = key
        require(len(block) == 36, "missing comparisons")
        fields = list(block[0])
        total = {
            k: sum((float if k in ("charge", "l1") else int)(r[k]) for r in block)
            for k in fields[fields.index("layer") + 1 :]
        }
        counts.append(
            dict(
                divisor=d,
                multiplier=dose,
                layout=layout,
                arm=arm,
                phase=phase,
                view=view,
                layer=layer,
                pairs=len(block),
                **total,
            )
        )
    for d, dose in sorted({k[:2] for k in group}):
        status = {}
        for v in VIEWS:

            def data(
                layout="feedback", arm="both", phase="post", field="passed", level=dose, d=d, v=v
            ):
                block = group[d, level, layout, arm, phase, v, "C"]
                if field == "responsive":
                    return crossed(block, lambda r: 1 - int(r["silent"]) / 2)
                return crossed(block, lambda r: int(r[field]))

            paired = {
                "relay-chain": data("relay") - data("chain"),
                "feedback-relay": data() - data("relay"),
                "chain-flat": data("chain") - data("flat"),
                "cut_i-cut_c": data(phase="cut_i") - data(phase="cut_c"),
                "both-repeat": data() - data(arm="repeat"),
                "both-frozen": data() - data(arm="frozen"),
                "post-pre": data() - data(phase="pre"),
            }
            if dose > 1:
                paired["dose-1"] = data() - data(level=1)
                paired["responsive-1"] = data(field="responsive") - data(
                    field="responsive", level=1
                )
            for name, difference in paired.items():
                values = interval(difference)
                effects.append(dict(divisor=d, multiplier=dose, view=v, contrast=name, **values))
                if v == ("base" if name == "responsive-1" else "two"):
                    status[name] = values
            if v == "base" and dose > 1:
                saturation = data(field="saturated").mean() / 2

        def gain(k, minimum=0, status=status):
            return status[k]["lo"] > 0 and status[k]["delta"] >= minimum

        gates[f"d{d}-x{dose}"] = {
            "relay": gain("relay-chain", 0.10),
            "feedback": gain("feedback-relay", 0.10) and gain("cut_i-cut_c"),
            "experience": all(gain(k) for k in ("both-repeat", "both-frozen", "post-pre")),
        }
        if dose > 1:
            gates[f"d{d}-x{dose}"].update(
                activity=gain("responsive-1", 0.20) and bool(saturation <= 0.10),
                transfer=gain("dose-1", 0.10),
            )
    by_layout = defaultdict(list)
    for r in rows(root / "sessions.csv.gz"):
        # The second training block has not begun. Repeat and regular probes are identical.
        if r["arm"] != "repeat":
            by_layout[r["divisor"], r.get("dose", 1), r["layout"], r["arm"]].append(r)
    for (d, u, layout, arm), block in by_layout.items():
        for layer in LAYERS:

            def measure(kind, when, layer=layer, block=block):
                return crossed(block, lambda r: int(r[f"{layer}_{kind}_{when}active"]))

            a, b = measure("new", ""), measure("repeat", "")
            x, y = measure("new", "before_"), measure("repeat", "before_")
            novel.append(
                dict(
                    divisor=d,
                    multiplier=u,
                    layout=layout,
                    arm=arm,
                    layer=layer,
                    pairs=len(block),
                    novel=int(a.sum()),
                    repeated=int(b.sum()),
                    pre_novel=int(x.sum()),
                    pre_repeated=int(y.sum()),
                    **interval((a - b) - (x - y)),
                )
            )
    write(root / "summary.csv", counts)
    write(root / "effects.csv", effects)
    write(root / "novelty.csv", novel)
    lab.save(root / "gates.json", gates)
    print(gates)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    report(p.parse_args().folder)
