"""Read-only comparison of equal physical prefixes and subsequent time windows."""

import argparse
import json
from collections import Counter
from pathlib import Path

from selectivity.tables import write

from .analysis import check


def timeline(path, limit=None):
    seen = set()
    functions = set()
    actions = Counter()
    cfg = json.loads((path / "manifest.json").read_bytes())
    totals = Counter()
    previous = None
    rows = []
    step = 0
    boundary = None
    with (path / "journal.jsonl").open("rb") as log:
        for line in log:
            if not line.endswith(b"\n"):
                break
            tick = json.loads(line)
            if tick["kind"] == "manual":
                raise ValueError(
                    "operator intervention, ineligible for closed-loop comparison"
                )
            if tick["kind"] != "live":
                continue
            step += 1
            r = tick["result"]
            action = tick["applied"]
            check(
                step == tick["step"] == r["step"] and r["action"] == action,
                "clock or actuator",
            )
            check(
                cfg["arm"] == r["mode"]
                and tick["changed"] == (tick["rgb"] != tick["after"]),
                "arm or frame",
            )
            if cfg["arm"] in ("frozen", "random"):
                check(r["growth"] == 0 and r["changes"] == 0, "fixed graph")
            if boundary is None:
                boundary = tick["start_us"]
            event = tick["event"]
            if event.get("used"):
                functions.add(event["click"])
            check(
                tick["seen"] == sum(1 << cfg["functions"].index(f) for f in functions),
                "unearned use",
            )
            actions[action] += 1
            totals.update(
                blocked=int(tick["blocked"]),
                changed=int(tick["changed"]),
                repeated=int(action != "wait" and action == previous),
                movements=int(action in ("left", "right", "up", "down")),
                silent=int(r["active"] == 0),
                saturated=int(r["active"] * 10 >= 2304),
                active_sum=r["active"],
                spikes=r["spikes"],
                growth=r["growth"],
                changes=r["changes"],
                clicks=int(action == "click"),
                use=int(bool(event.get("used"))),
                new_images=int(tick["after"] not in seen),
            )
            seen.add(tick["after"])
            previous = action
            if step == 600 or step % 6000 == 0 or step == limit:
                rows.append(
                    dict(
                        arm=cfg["arm"],
                        step=step,
                        host_us=tick["us"] - boundary,
                        sim_ms=step * 100,
                        functions=len(functions),
                        **totals,
                        **{
                            a: actions[a]
                            for a in (
                                "left",
                                "right",
                                "up",
                                "down",
                                "click",
                                "a",
                                "b",
                                "wait",
                            )
                        },
                    )
                )
            if step == limit:
                break
    check(limit is None or step == limit, "requested prefix not yet available")
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--complete", type=int)
    args = p.parse_args()
    rows = timeline(args.folder, args.complete)
    if args.complete:
        write(args.folder / "timeline.csv", rows)
    print(json.dumps(rows[-1] if rows else {}))
