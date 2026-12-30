"""Independently specify each registered contact pool and check all learning trajectories."""

from argparse import ArgumentParser
from functools import partial
from pathlib import Path

from sensory_organization.trials import read

from .audit_question_memory import audit
from .cohort import records

SEEDS = range(31310, 31334)
THRESHOLDS = {
    "standard": (1.08, 0.26, 0.54),
    "selected": (1.025, 0.21, 0.45),
    "small": (0.925, 0.1, 0.235),
}


def check(kind, source, total, thresholds, spec):
    cfg = spec["config"]
    prediction = cfg["regulator"]
    values = (cfg["threshold"], prediction["low"], prediction["high"])
    if (
        spec["second"] != kind
        or spec["program"] != "SSNNNN"
        or values != THRESHOLDS[thresholds]
        or cfg["maintenance"]["every"] != 1
        or spec["retrieval"] is not None
        or spec["frozen_after"] is not None
    ):
        raise ValueError("different stimulus or threshold comparison")
    limits = cfg["maintenance"]["caps"].copy()
    if limits.pop("motor") != 0.5:
        raise ValueError("changed motor capacity")
    if source:
        if set(limits) != {"question"}:
            raise ValueError("missing common outgoing cap")
        active = 256 if "questions" in cfg.get("dual", {}) else 128
        actual = active * limits["question"]
    else:
        if (
            set(limits) != {"prediction", "gate"}
            or abs(limits["gate"] / limits["prediction"] - 1.075) > 1e-12
        ):
            raise ValueError("wrong division across targets")
        actual = 32 * sum(limits.values())
    if abs(actual - total) > 1e-10:
        raise ValueError("different total limit")


def checks():
    specs = {
        "initial": (False, 66.4, "standard"),
        "threshold": (False, 66.4, "selected"),
        "total": (False, 166.4, "standard"),
        "unshifted": (True, 166.4, "standard"),
        "small": (True, 66.4, "small"),
    }
    out = {"physical-" + k: partial(check, "physical", *args) for k, args in specs.items()}
    for kind in ("physical", "same", "separate", "permuted"):
        for tag in ("source", "target"):
            out[kind + "-" + tag] = partial(check, kind, tag == "source", 166.4, "selected")
    return out


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument(
        "--signals", type=Path, default=Path(__file__).parent / "results/glyph-field.jsonl.xz"
    )
    a = p.parse_args()
    print(
        audit(
            records(a.archive), read(a.estimates), records(a.signals), seeds=SEEDS, confirm=checks()
        )
    )
