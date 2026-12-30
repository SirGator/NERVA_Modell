"""Identify the same decisions in both histories, with paired retrieval and a common suffix."""

from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean

from sensory_organization.audit_temporal import assert_equal, input_bits, observed
from sensory_organization.temporal import same_config
from sensory_organization.trials import read

from .audit_glyph_roles import banks
from .audit_question_confirmation import checks
from .audit_question_layout import ROOT
from .audit_question_memory import outcome, reference
from .cohort import batches, records

SEEDS = range(31370, 31394)
ARMS = ("threshold", "target")
ORDERS = ("flip", "original")
NAMES = {"-".join(k) for k in product(ARMS, ORDERS, ("opposite", "previous"), ("control", "q130"))}


def training(x):
    return {k: v for k, v in x.items() if k not in ("retrieval", "tests")}


def paired_training(rows):
    if set(rows) != NAMES:
        raise ValueError("unbalanced conditions")
    for arm, order in product(ARMS, ORDERS):
        group = f"{arm}-{order}"
        for suffix in ("opposite", "previous"):
            initial = rows[f"{group}-{suffix}-control"]
            capped = rows[f"{group}-{suffix}-q130"]
            for a, b in zip(initial, capped, strict=True):
                if training(a) != training(b) or "retrieval" in a or "exchange" in b:
                    raise ValueError("changed learning before recall")
                state = b["retrieval"]
                if state["weights"][1] != b["weights"][1] or state["boundary"]["step"] != 288:
                    raise ValueError("changed motor weights or wrong retrieval time")
                if state["weights"] == b["weights"] and a["tests"] != b["tests"]:
                    raise ValueError("a zero change altered recall")
        for a, b in zip(
            rows[group + "-previous-control"], rows[group + "-opposite-control"], strict=True
        ):
            for i, (t, u) in enumerate(zip(a["training"], b["training"], strict=True)):
                x, y = observed(t), observed(u)
                if input_bits(x) != input_bits(y):
                    raise ValueError("different order of examples")
                demos = [v.get(6201, 0) >> 128 & 0xFFFFFFFF for v in (x, y)]
                if (demos[0] == demos[1]) != (i >= 96):
                    raise ValueError("unequal later practice or equal initial targets")


def summarize(starts):
    totals = {}
    counts = {}
    for n, data in starts.items():
        counts[n] = {}
        for arm, order in product(ARMS, ORDERS):
            prefix = f"{arm}-{order}"
            samples = [
                data[prefix + "-" + k]["masks"]
                for k in ("previous-control", "previous-q130", "opposite-control", "opposite-q130")
            ]
            for field in ("correct", "transfer", "internal"):
                for j in range(9 if field == "transfer" else 18):

                    def hit(i, step="288", name="first", samples=samples, field=field, j=j):
                        return int(bool(samples[i][step][name][field] & (1 << j)))

                    initial = hit(0, "96")
                    eligible = initial * hit(2, "96") * (1 - hit(0))
                    returned = eligible * hit(1) * hit(3)
                    old_b, new_b, other_b = (hit(i, name="second") for i in (0, 1, 3))
                    values = {
                        "initial": initial,
                        "eligible": eligible,
                        "before": hit(0),
                        "after": hit(1),
                        "lost": initial * hit(0) * (1 - hit(1)),
                        "simple": initial * (1 - hit(0)) * hit(1),
                        "returned": returned,
                        "new_before": old_b,
                        "new_after": new_b,
                        "joint_before": initial * hit(0) * old_b,
                        "joint": initial * hit(1) * new_b,
                        "both": returned * new_b * other_b,
                    }
                    keys = [arm, prefix]
                    if field == "correct":
                        counts[n][arm] = counts[n].get(arm, 0) + returned
                        keys.append(arm + "-" + ["zoom2", "joint", "bold"][j // 6])
                    for k in keys:
                        totals.setdefault(k, {}).setdefault(field, Counter()).update(values)
    return totals, counts


def audit(rows, x, raster):
    if set(x["means"]) != NAMES or set(x["starts"]) != set(map(str, SEEDS)):
        raise ValueError("wrong conditions or starts")
    glyphs = banks(raster)["adklotv", "legacy"]
    alternate = {(v, {"w": "g", "g": "w"}.get(c, c)): b for (v, c), b in glyphs.items()}
    counters = Counter()
    plans = checks()
    for expected, (seed, block) in zip(SEEDS, batches(rows), strict=True):
        if seed != expected or len(block) != len(NAMES) or set(x["starts"][str(seed)]) != NAMES:
            raise ValueError("missing start or treatment")
        pairs = {}
        for row in block:
            meta = row["description"]
            k, spec = meta["name"], meta["spec"]
            arm, order, version, mode = k.split("-")
            opposite = version == "opposite"
            caps = None if mode == "control" else {"question": 1.3}
            plans["physical-" + arm](spec | {"retrieval": None, "program": "SSNNNN"})
            if (
                spec["layout"] != "legacy"
                or spec["flip"] != (order == "flip")
                or spec["retrieval"] != caps
                or spec["program"] != ("NNNNNN" if opposite else "SSNNNN")
            ):
                raise ValueError("different practice or intervention")
            outputs = [record["response"] for record in row["records"]]
            if any(
                r["seed"] != seed or not same_config(r["timed_visual"], spec["config"])
                for r in outputs
            ):
                raise ValueError("different network")
            pairs[k] = outputs
            result = reference(
                outputs,
                seed,
                "physical",
                alternate if order == "flip" else glyphs,
                counters,
                retrieval=caps,
                opposite=opposite,
            )
            if result != x["starts"][str(seed)][k]:
                raise ValueError("wrong responses after reversing the initial history")
        paired_training(pairs)
    for k in NAMES:
        data = [outcome(v[k]) for v in x["starts"].values()]
        assert_equal(x["means"][k], {m: mean(v[m] for v in data) for m in data[0]})
    totals, counts = summarize(x["starts"])
    if totals != x["totals"] or counts != x["counts"]:
        raise ValueError("unmatched history-dependent returns")
    return dict(counters)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--signals", type=Path, default=ROOT / "glyph-field.jsonl.xz")
    a = p.parse_args()
    print(audit(records(a.archive), read(a.estimates), records(a.signals)))
