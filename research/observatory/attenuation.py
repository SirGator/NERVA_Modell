"""Cross-check free01 weight reconstructions, motor arrivals and paired interventions."""

import gzip
import json
from argparse import ArgumentParser
from pathlib import Path

from .attenuation_replay import AGES, PREFIX, N
from .line_evidence import ARCHIVE as ORIGINAL
from .line_evidence import check
from .line_history import read
from .live import physical_channels
from .visual_drift import REVISION, balance

ARCHIVE = Path(__file__).with_name("attenuation.json.gz")
BLOCK = 50
DYNAMIC = {"intact", "no_learning"}
LEARNING = {"intact", "pair", "corrected"}
CUTS = ("cut", "cut_inhibitory", "cut_excitatory")
ARMS = (
    DYNAMIC
    | LEARNING
    | set(CUTS)
    | {"cut_added", "cut_baseline"}
    | {"frozen", "visual", "half", "motor", "current", "visual_current", "uniform_motor"}
)


def emitted(weights, counts):
    w = dict(weights)
    check(
        len(weights) == len(counts) == len(w) == 105
        and set(w) == set(dict(counts))
        and all(256 <= src < 512 and n >= 0 for src, n in counts),
        "motor sources disagree",
    )
    total = sum(n for _, n in counts)
    check(total > 0, "no direct motor emissions")
    return sum(w[src] * n for src, n in counts) / total


def summarize(raw, offset):
    rows = raw["rows"]
    check(len(rows) == N, "incomplete continuation")
    setup = raw["setup"]
    for i, r in enumerate(rows):
        check(set(r) - {"weights", "cells"} == ARMS, "missing branch")
        for arm in ARMS:
            v = r[arm]
            check(
                v["end"] == (offset + i + 1) * 50000
                and v["start"] == v["end"] - 49999
                and v["copies"] == r["intact"]["copies"]
                and v["sensory"] == r["intact"]["sensory"]
                and len(v["core"]) == 256
                and len(v["motor"]) == 105,
                "different clock, input or layout",
            )
    blocks = []
    for start in range(0, N, BLOCK):
        part = rows[start : start + BLOCK]
        arms = {}
        for arm in ARMS:
            vs = [r[arm] for r in part]
            action = [set(physical_channels("desktop-peak", raw["layout"], v)) for v in vs]
            arms[arm] = {
                "core": sum(sum(v["core"]) for v in vs),
                "motor": sum(sum(v["motor"]) for v in vs),
                "silent": sum(not any(v["motor"]) for v in vs),
                "no_action": sum(not a for a in action),
                **{
                    k: sum(v[k] for v in vs)
                    for k in ("formed", "removed", "changes", "core_homeostasis")
                },
                "end_weights": part[-1]["weights"][arm],
            }
        blocks.append({"arms": arms, "cells": part[-1]["cells"]})
    counts = [
        [src, sum(r["frozen"]["core"][src - 256] for r in rows)]
        for src, _ in setup["output_weights"]
    ]
    return {k: v for k, v in raw.items() if k not in ("rows", "layout")} | {
        "blocks": blocks,
        "counts": counts,
        "weighted": [
            emitted(setup[name], counts) for name in ("output_weights", "donor_output_weights")
        ],
    }


def controls(age):
    setup = age["setup"]
    weights = setup["weights"]
    check(set(weights) == ARMS, "incomplete treatments")
    v, m = weights["frozen"]
    dv, dm = setup["donor_weights"]
    for arm in ARMS:
        a, b = weights[arm]
        expected = (
            dv if arm in ("visual", "visual_current") else (v + dv) / 2 if arm == "half" else v
        )
        check(
            abs(a - expected) < 1e-4 and abs(b - (dm if arm == "motor" else m)) < 1e-4,
            "incorrect transfer",
        )
    for name, total, avg in zip(
        ("output_weights", "donor_output_weights"), (m, dm), age["weighted"], strict=True
    ):
        check(
            abs(sum(w for _, w in setup[name]) - total) < 1e-5
            and abs(emitted(setup[name], age["counts"]) - avg) < 1e-9,
            "wrong activity-weighted estimate",
        )
    for k in ("blocked", "cancelled"):
        check(
            setup["edits"]["cut"][k] == sum(setup["edits"][arm][k] for arm in CUTS[1:]),
            "cut partition",
        )
        check(
            setup["edits"]["cut_inhibitory"][k]
            == sum(setup["edits"][arm][k] for arm in ("cut_baseline", "cut_added")),
            "inhibitory partition",
        )
    check(len(age["blocks"]) == N // BLOCK, "incorrect duration")
    for block in age["blocks"]:
        check(set(block["arms"]) == ARMS, "incomplete results")
        for arm, b in block["arms"].items():
            check(
                0 <= b["silent"] <= b["no_action"] <= BLOCK and b["motor"] >= BLOCK - b["silent"],
                "motor accounting",
            )
            if arm not in LEARNING:
                check(not b["changes"] and b["end_weights"] == weights[arm], "unexpected learning")
            if arm not in DYNAMIC:
                check(
                    not (b["formed"] or b["removed"] or b["core_homeostasis"]),
                    "unexpected maintenance",
                )


def verify(data):
    stages = read(ORIGINAL)["history"]["segments"] + [
        read(ORIGINAL.with_name("line-04.json.gz"))["extension"][0]["history"]
    ]
    drift = data["visual"]
    path = data["motor"]
    check(
        drift["framework"] == REVISION
        and path["sources"] == 105
        and len({a["binary"] for a in data["ages"]}) == 1,
        "different model",
    )
    check(
        path["segments"][-1]["windows"] == 4000 and not path["segments"][-1]["sealed"],
        "wrong motor prefix",
    )
    inhibitory = data["ages"][0]["setup"]["edits"]["cut_inhibitory"]["blocked"]
    baseline = inhibitory
    for i, (s, d, a) in enumerate(zip(stages, drift["segments"], data["ages"], strict=True)):
        donor = 3 if not i else 0
        setup = a["setup"]
        check(
            s["journal_sha256"] == path["segments"][i]["sha256"] == d["journal_sha256"]
            and setup["framework"] == REVISION
            and a["source"] == s["model_sha256"]
            and a["donor"] == stages[donor]["model_sha256"]
            and a["prefix"] == PREFIX[i]
            and setup["start"] == AGES[i] * 50000 + 1
            and setup["donor"] == AGES[donor] * 50000 + 1
            and d["phases"][-1]["end"] == AGES[i],
            "different lineage",
        )
        check(
            setup["donor_weights"] == data["ages"][donor]["setup"]["weights"]["frozen"]
            and setup["donor_output_weights"] == data["ages"][donor]["setup"]["output_weights"]
            and setup["edits"]["cut"]["blocked"] + 1759 == s["synapses_at_end"],
            "different donor or core",
        )
        changes = path["segments"][i]["changes"]
        inhibitory += changes["inhibitory"]
        check(
            changes["inhibitory"] + changes["excitatory"] == sum(p["formed"] for p in s["phases"])
            and changes["removed"] == sum(p["removed"] for p in s["phases"])
            and setup["edits"]["cut_inhibitory"]["blocked"] == inhibitory
            and setup["edits"]["cut_baseline"]["blocked"] == baseline,
            "inhibitory inventory mismatch",
        )
        if not i:
            check(
                all(block["arms"]["cut_added"] == block["arms"]["frozen"] for block in a["blocks"]),
                "empty cut changed behavior",
            )
        for label, phases in [
            ("recorded", d["phases"]),
            ("shifted", [p["shifted_post"] for p in d["phases"]]),
        ]:
            result = balance(phases)
            check(
                result == d[label + "_balance"]
                and abs(result["ltp"] - result["ltd"] - result["published_net"]) < 1e-4,
                "weight imbalance",
            )
        check(
            abs(setup["weights"]["frozen"][0] - d["phases"][-1]["end_weight"]) < 1e-4,
            "reconstructed weights differ from checkpoint",
        )
        controls(a)
    return AGES[-1]


def assemble(folder):
    return {
        "visual": read(Path("target/visual-drift/report.json")),
        "motor": read(Path("target/motor-path/report.json")),
        "ages": [
            summarize(read(folder / f"age-{i}.json.gz"), offset) for i, offset in enumerate(AGES, 1)
        ],
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--assemble", type=Path)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    if args.assemble:
        result = assemble(args.assemble)
        verify(result)
        blob = json.dumps(result, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
        with args.archive.open("xb") as file:
            file.write(gzip.compress(blob, mtime=0))
    print("verified through", verify(read(args.archive)), "plus separate 200/4000 window prefixes")
