"""Audit paired Baby-1 workbench sessions and publish their compact journals."""

import argparse
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from .study import ARMS, FOLLOWUP_ARMS, ORIGINS, audit

SEEDS = (90601, 90602)
STEPS = 72
BLOCK_STEPS = 12


def compare(sessions, arms=ARMS):
    require([(r["summary"]["seed"], r["summary"]["arm"]) for r in sessions] ==
            list(product(SEEDS, arms)), "incomplete paired design")
    starts = set()
    binaries = set()
    paired = {}
    table = []
    for record in sessions:
        config, summary, rows = (record[key] for key in ("config", "summary", "journal"))
        require(summary["steps"] == STEPS and config["block_steps"] == BLOCK_STEPS,
                "unexpected observation budget")
        binaries.add(config["environment"]["binary"])
        positions = [row for row in rows if row["kind"] == "position"]
        expected = [list(ORIGINS[index % len(ORIGINS)]) for index in range(STEPS // BLOCK_STEPS)]
        require([row["xy"] for row in positions] == expected, "different workbench schedule")
        starts.add(positions[0]["after"])
        live = [row for row in rows if row["kind"] == "live"]
        inventory = tuple(live[0]["result"][key] for key in ("cells", "edges", "topology"))
        seed, arm = summary["seed"], summary["arm"]
        require(paired.setdefault(seed, inventory) == inventory, "unpaired network start")
        resumed_arm = "joint-tie-break" if arms == FOLLOWUP_ARMS else "joint"
        require(summary["restarts"] == ([36] if (seed, arm) == (90601, resumed_arm) else []),
                "unexpected restart schedule")
        table.append(dict(
            seed=seed, arm=arm, steps=summary["steps"], model_us=summary["model_us"],
            host_us=summary["host_us"], visible_uses=summary["visible_uses"],
            discovered=len(summary["discovered"]), reused=len(summary["reused"]),
            distinct_functions=len(summary["first_uses"]), weight_changes=summary["weight_changes"],
            restart_step=36 if summary["restarts"] else None,
        ))
    require(len(starts) == len(binaries) == 1, "initial RGB or native binary differs")
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("guests", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--replay-native", action="store_true")
    parser.add_argument("--tie-break-study", action="store_true")
    args = parser.parse_args()
    arms = FOLLOWUP_ARMS if args.tie_break_study else ARMS
    args.output.mkdir(parents=True, exist_ok=True)
    records = []
    with TemporaryDirectory() as work:
        for seed, arm in product(SEEDS, arms):
            path = Path(work) / f"{seed}-{arm}.json.gz"
            audit(args.guests / f"{seed}-{arm}", path, args.replay_native)
            records.append(runner.load(path))
    table = compare(records, arms)
    runner.save(args.output / "observations.json.gz", {"records": records})
    write(args.output / "sessions.csv", table)
    for row in table:
        print(row)


if __name__ == "__main__":
    main()
