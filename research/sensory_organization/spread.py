"""Cross the two phases of local recurrence over all three-sign exposure sets."""

from .signed_onset import condition
from .triples import INDICES, SUBSETS, capture, check, run
from .triples import describe as score

REVISION = "47103c3550907090f27fb3b4f410abc75bb0b70c"
ARMS = {
    "fast": (0.049, 0.049, 30),
    "learning": (0.049, 0.0, 30),
    "recall": (0.0, 0.049, 30),
    "slow": (0.049, 0.049, 1200),
    "cut": (0.0, 0.0, 30),
}


def recurrent(letters, strength, probe, delay):
    return condition(
        letters,
        direct=0.7,
        neighbor=0.0,
        spread={"strength": strength, "probe": probe, "delay": delay},
    )


def designs(groups=SUBSETS, arms=ARMS):
    plans = {}
    for q in groups:
        for name, cfg in arms.items():
            plans[f"{name}-{q}"] = recurrent(q, *cfg)
        plans["wide-" + q] = condition(q, neighbor=0.26)
    return plans


def paired(rows):
    for a, b in (("fast", "learning"), ("recall", "cut")):
        for field in ("weights", "exposure"):
            if rows[a][field] != rows[b][field]:
                raise ValueError(f"{field} changed before the recall intervention")
    if rows["slow"]["weights"] != rows["cut"]["weights"]:
        raise ValueError("late propagation changed learning")
    for result in rows.values():
        if result["pixels"] != rows["fast"]["pixels"]:
            raise ValueError("different sparse fields")
    for key in ARMS:
        if (
            rows[key]["recurrent_contacts"] != rows["fast"]["recurrent_contacts"]
            or rows[key]["contacts"] != rows["fast"]["contacts"]
        ):
            raise ValueError("unmatched recurrent graphs")


def describe(rows, groups=SUBSETS, arms=ARMS):
    panels = {}
    for row in rows:
        meta = row["description"]
        name, q = meta["name"].split("-")
        panels.setdefault((meta["seed"], q), {})[name] = row["records"][0]["response"]
    for panel in panels.values():
        paired(panel)
    return score(rows, [*arms, "wide"], groups)


if __name__ == "__main__":
    run(INDICES, designs(), describe, REVISION, capture, check)
