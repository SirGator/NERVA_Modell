"""Independently recover the two directional comparisons from counts of motor choices."""

from argparse import ArgumentParser
from itertools import product
from pathlib import Path

import numpy as np

from .audit_confirmation import recount
from .trials import read

TIMES = ("interleaved", "inverted")
GROUPS = ("el", "le", "early", "late")
STAGES = ("free", "acute", "held")
SEEDS = range(29400, 29440)


def observed(block):
    for trial in block["trials"]:
        cfg = trial["description"]
        t, k, hold, order = cfg["name"].split("-")
        info = cfg["spec"]["intervention"]
        if not info["baseline"] or info["practice"] != bool(int(hold)):
            raise ValueError("unexpected intervention")
        mask = block["mask"][t]
        if k in ("el", "le"):
            first = 5 if (k == "el") == (t == "inverted") else 0
            ids = [
                12 * j + pos
                for j, row in enumerate(mask["local"], 240)
                for pos, s in enumerate(row)
                if s % 10 // 5 == first // 5 and j % 10 // 5 != first // 5
            ]
        else:
            ids = sorted(x[int(k == "late")] for x in mask["pairs"])
        if info["contacts"] != ids:
            raise ValueError("wrong physical contacts")
        for stage in ("held",) if hold == "1" else ("free", "acute"):
            outputs = []
            for record in trial["records"]:
                phases = record["response"]["series"]
                panel = phases[:1]
                for phase in phases[1:]:
                    cut = phase["intervention"]
                    if (
                        cut["release"] != phase["responses"]
                        or len(ids) != cut["n"]
                        or (stage == "held" and cut["initial"] != phase["responses"])
                    ):
                        raise ValueError("incorrect restoration")
                    panel.append(
                        {
                            "step": phase["step"],
                            "responses": cut["initial"] if stage == "acute" else phase["responses"],
                        }
                    )
                outputs.append({"response": {"series": panel}})
            yield {
                "description": {
                    "seed": cfg["seed"],
                    "name": f"{t}-{k}-{stage}-" + ("ab" if order == "0" else "ba"),
                },
                "records": outputs,
            }


def verify(raw, results):
    checks = 0
    delta = {k: [] for k in ("acute", "held")}
    for block, seed in zip(raw, SEEDS, strict=True):
        expected = {
            (f"{t}-{k}-{phase}", order, seed)
            for t, k, phase, order in product(TIMES, GROUPS, STAGES, ("ab", "ba"))
        }
        values = recount(observed(block), expected)
        rates = {}
        for k, phase in product(GROUPS, STAGES):
            x = [values[f"{t}-{k}-{phase}", seed] for t in TIMES]
            rates[k, phase] = sum(r["both"] for r in x)
            base = results["starts"][str(seed)][f"{k}-{phase}"]
            for field in ("both", "acquire", "kept", "old", "new", "tie", "silent", "accuracy"):
                total = (
                    96
                    if field == "both"
                    else (192 if field in ("accuracy", "silent", "tie") else 48)
                )
                if abs(base[field] * total - sum(r[field] for r in x)) > 1e-8:
                    raise ValueError("recount mismatch")
                checks += 1
        for key, counts in delta.items():
            counts.append(rates["el", key] - rates["le", key])
    indices = np.random.default_rng(20261230).integers(len(SEEDS), size=(99999, len(SEEDS)))
    for k, scores in delta.items():
        ref = results["primary"][k]
        values = np.asarray(scores)
        ci = np.quantile(values[indices].sum(axis=1), [0.0125, 0.9875]) / (96 * len(SEEDS))
        if abs(values.mean() / 96 - ref["mean"]) > 1e-12 or not np.allclose(
            ci, ref["interval"], rtol=0, atol=1e-10
        ):
            raise ValueError("different primary interval")
    return {"start_measures": checks, "net_switches": {k: sum(v) for k, v in delta.items()}}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(verify(read(args.archive), read(args.estimates)))
