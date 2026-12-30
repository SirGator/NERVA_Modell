"""Cross-check conditional action, silence and partial/full reversals without the task scorer."""

import json
import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path

from .audit_confirmation import fires
from .audit_position import audit as full_panel
from .trials import read


def recount(trials, summary):
    singles = defaultdict(Counter)
    paired = []
    for row in trials:
        d = row["description"]
        seq = [q["response"]["series"][-1]["responses"] for q in row["records"]]
        if len(seq) != 2 or any(len(batch) != 241 or fires(batch[-1]) is not None for batch in seq):
            raise ValueError("unexpected panel")
        paired.append(
            {
                "description": d,
                "records": [
                    {"response": {"series": [{"responses": x[:144] + x[-1:]}]}} for x in seq
                ],
            }
        )
        pools = list(range(4))
        random.Random(f"ports/{d['seed']}").shuffle(pools)
        for group in range(24):
            stats = singles[d["name"], "partial-seen" if group < 12 else "partial-new"]
            j = 144 + group * 4
            success = []
            for pos, action_world in enumerate((0, 1, 1, 0)):
                hit = fires(seq[action_world][j + pos]) == pools[group % 4]
                quiet = not any(seq[1 - action_world][j + pos]["motor"])
                stats["hit"] += hit
                stats["quiet"] += quiet
                stats["both"] += hit and quiet
                success.append(hit and quiet)
            stats["complete"] += all(success)
            stats["n"] += 1
    checks = full_panel(
        paired, [{k: v for k, v in x.items() if not k.startswith("partial-")} for x in summary]
    )
    for row in summary:
        for tag in ("partial-seen", "partial-new"):
            values = singles[row["name"], tag]
            if values["n"] != 12 * row["n"]:
                raise ValueError("incomplete sample")
            for key in ("hit", "quiet", "both", "complete"):
                size = values["n"] * (1 if key == "complete" else 4)
                if abs(values[key] / size - row[tag][key]) > 1e-10:
                    raise ValueError((row["name"], tag, key))
    return checks | {
        "extra_checks": 4 * len(singles),
        "single_switches": sum(s["n"] * 4 for s in singles.values()),
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("summary", type=Path)
    args = p.parse_args()
    print(
        recount(
            read(args.archive), [json.loads(line) for line in args.summary.read_text().splitlines()]
        )
    )
