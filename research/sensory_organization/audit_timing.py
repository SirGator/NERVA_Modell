"""Audit both regional contrasts from all motor timestamps without the primary scoring code."""

import gzip
import json
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

from .audit_confirmation import recount

PHASES = ("00", "01", "10", "11")
TIMES = ("split", "reverse", "interleaved", "inverted", "uniform")
STARTS = range(29200, 29240)


def project(raw):
    for row in raw:
        for silent in (0, 1):
            d = row["description"]
            train, timing, order = d["name"].split("-")
            records = []
            for record in row["records"]:
                stages = record["response"]["series"]
                panel = [stages[0]]
                for stage in stages[1:]:
                    cut = stage["intervention"]
                    if cut["release"] != stage["responses"] or cut["n"] != 1440:
                        raise ValueError("unbalanced contact intervention")
                    values = cut["muted"] if silent else stage["responses"]
                    panel.append({"step": stage["step"], "responses": values})
                records.append({"response": {"series": panel}})
            yield {
                "description": {"seed": d["seed"], "name": f"{train}{silent}-{timing}-{order}"},
                "records": records,
            }


def verify(raw, estimates):
    required = {
        (phase + "-" + t, order, s)
        for s in STARTS
        for t in TIMES
        for phase in PHASES
        for order in ("ab", "ba")
    }
    values = recount(project(raw), required=required)
    checks = 0
    for (arm, seed), row in values.items():
        phase, t = arm.split("-")
        base = estimates["starts"][str(seed)][phase][t]
        for k in ("both", "acquire", "kept", "old", "new", "tie", "silent", "accuracy"):
            n = 48 if k == "both" else (96 if k in ("tie", "silent", "accuracy") else 24)
            if abs(row[k] - n * base[k]) > 1e-8:
                raise ValueError((arm, seed, k, row[k], base[k]))
            checks += 1

    def d(phase):
        return np.array(
            [
                sum(
                    values[(f"{phase}-{t}", s)]["both"] * sign
                    for t, sign in zip(TIMES[:4], (1, 1, -1, -1), strict=True)
                )
                for s in STARTS
            ]
        )

    draws = np.random.default_rng(20261230).integers(40, size=(99999, 40))
    for k, data in (("00", d("00")), ("combined", d("00") - d("11"))):
        ref = estimates["primary"][k]
        ci = np.quantile(data[draws].sum(axis=1), [0.0125, 0.9875]) / (96 * 40)
        if abs(data.mean() / 96 - ref["mean"]) > 1e-12 or not np.allclose(
            ci, ref["interval"], rtol=0, atol=1e-10
        ):
            raise ValueError("different estimate or bootstrap")
    return {"start_measures": checks, "intervals": 2, "release_checks": len(raw) * 8}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    args = p.parse_args()
    print(
        verify(
            *[json.loads(gzip.decompress(x.read_bytes())) for x in (args.archive, args.estimates)]
        )
    )
