"""Independently verify caps on the final read-only fork and identity of everything learned."""

from argparse import ArgumentParser
from functools import partial
from pathlib import Path

from sensory_organization.trials import read

from .audit_question_confirmation import checks
from .audit_question_memory import audit as inspect
from .cohort import batches, records


def limits():
    stages = {
        "control": None,
        "gate": {"gate": 1.075},
        "prediction": {"prediction": 1.0},
        "both": {"gate": 1.075, "prediction": 1.0},
    }
    for amount in range(40, 131, 15):
        stages["q" + str(amount)] = {"question": amount / 100}
    return {
        arm + "-" + label: op
        for arm in ("threshold", "source", "target")
        for label, op in stages.items()
    }


def fixed(check, caps, spec):
    if spec["retrieval"] != caps:
        raise ValueError("unapproved retrieval limit")
    check(spec | {"retrieval": None})


def unchanged(rows):
    for _, block in batches(rows):
        by_arm = {r["description"]["name"]: r["records"] for r in block}
        for row in block:
            key = row["description"]["name"]
            ref = by_arm[key.split("-")[0] + "-control"]
            for a, b in zip(row["records"], ref, strict=True):
                x, y = a["response"], b["response"]
                if {k: v for k, v in x.items() if k not in ("retrieval", "tests")} != {
                    k: v for k, v in y.items() if k != "tests"
                }:
                    raise ValueError("modified history or learned state")
                if "retrieval" in x:
                    diag = x["retrieval"]
                    if diag["weights"][1] != x["weights"][1] or ("exchange" in x):
                        raise ValueError("motor projection or contact exchange")
                    if diag["weights"] == x["weights"] and x["tests"] != y["tests"]:
                        raise ValueError("a zero change altered the answer")
            yield row


def audit(rows, x, raster):
    base = checks()
    controls = {
        k: partial(fixed, base["physical-" + k.split("-")[0]], v) for k, v in limits().items()
    }
    return inspect(unchanged(rows), x, raster, confirm=controls, interventions=limits())


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument(
        "--signals", type=Path, default=Path(__file__).parent / "results/glyph-field.jsonl.xz"
    )
    args = p.parse_args()
    print(audit(records(args.archive), read(args.estimates), records(args.signals)))
