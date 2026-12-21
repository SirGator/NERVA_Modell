"""Validate paired Baby-0 probes and emit an auditable JSON comparison."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from .transfer import ARMS
from .vm import require


def read_probe(path, budget):
    raw = path.read_bytes()
    report = json.loads(raw)
    rows = report.pop("steps")

    def check(condition, reason):
        require(condition, f"{path}: {reason}")

    check([row["step"] for row in rows] == list(range(1, budget + 1)), "step budget or order")
    check(rows[0]["rgb"] == report["start_frame"] and all(
        a["after"] == b["rgb"] for a, b in zip(rows, rows[1:])
    ), "broken frame chain")
    arm = report["arm"]
    check(arm in ARMS, "unknown arm")
    expected_age = 0 if arm == "initial" else report["guest_step"]
    check(report["model_step"] == expected_age, "unmatched model age")
    used = [row for row in rows if row["event"].get("used")]
    hits = [row["step"] for row in used if row["event"]["click"] == report["target"]]
    check(report["hits"] == len(hits) and report["first_hit"] == next(iter(hits), None),
          "incorrect target count")
    if arm in ("frozen", "random"):
        check(all(row["changes"] == row["growth"] == 0 for row in rows),
              "plasticity in control")
    return dict(report, probe_digest=hashlib.sha256(raw).hexdigest(),
                uses=dict(Counter(row["event"]["click"] for row in used)),
                action_counts=dict(Counter(row["action"] for row in rows)),
                changed_weights=sum(row["changes"] for row in rows),
                growth=sum(row["growth"] for row in rows))


def compare(groups, budget):
    require(budget > 0 and bool(groups), "positive budget and at least one group required")
    reports = []
    successes = dict.fromkeys(ARMS, 0)
    seen = set()
    paired_fields = ("seed", "sensor", "direction", "moves", "target", "guest_step",
                     "guest_digest", "start_frame", "start_xy")
    for group in groups:
        trials = [read_probe(Path(f"{group}-{arm}") / "probe.json", budget) for arm in ARMS]
        joint = trials[0]
        key = (joint["seed"], joint["direction"], joint["moves"], joint["target"])
        require(key not in seen, f"{group}: duplicate probe condition")
        seen.add(key)
        for arm, trial in zip(ARMS, trials):
            require(trial["arm"] == arm, f"{group}: expected arm {arm}")
            require(all(trial[field] == joint[field] for field in paired_fields),
                    f"{group}: unmatched probe conditions for {arm}")
            successes[arm] += trial["first_hit"] is not None
        reports.extend(trials)
    return dict(budget=budget, reports=reports, successes=successes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=60)
    parser.add_argument("groups", nargs="+", type=Path, help="directory prefixes before the arm suffix")
    args = parser.parse_args()
    print(json.dumps(compare(args.groups, args.steps), indent=2, sort_keys=True))
