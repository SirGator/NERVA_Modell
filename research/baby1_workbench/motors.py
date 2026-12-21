"""Summarize why the native motor readout waits on the workbench."""

import argparse
from collections import Counter
from pathlib import Path

from neural_scaling import runner
from selectivity.tables import write

from .study import earliest_group


def summarize(archive):
    table = []
    for record in archive["records"]:
        config, summary, rows = (record[key] for key in ("config", "summary", "journal"))
        midpoint = summary["steps"] // 2
        for half in (1, 2):
            counts = Counter()
            for row in rows:
                if row["kind"] != "live" or (1 if row["step"] <= midpoint else 2) != half:
                    continue
                result = row["result"]
                eligible = earliest_group(result)
                label = "no_quorum" if not eligible else "tie" if len(eligible) > 1 else "single"
                counts[label] += 1
                counts["wait"] += result["action"] == "wait"
                counts["click"] += result["action"] == "click"
                counts["resolved_ties"] += config["arm"] == "joint-tie-break" and len(eligible) > 1
                counts["visible_use"] += bool(row["event"].get("used")) and row["rgb"] != row["after"]
            table.append(dict(seed=config["seed"], arm=config["arm"], half=half,
                              **{key: counts[key] for key in (
                                  "no_quorum", "tie", "single", "wait", "click", "resolved_ties", "visible_use"
                              )}))
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = summarize(runner.load(args.archive))
    write(args.output, rows)
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
