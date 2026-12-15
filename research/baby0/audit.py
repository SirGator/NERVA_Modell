"""Read-only validation of the latest fully committed step and its two physical states."""

import argparse
import gzip
import json
from collections import Counter
from pathlib import Path

from ndm_desktop.model import digest

from .state import verify
from .vm import ACTIONS, FUNCTIONS, motion, require


def audit(folder):
    slot, snapshot = verify(folder)
    config = json.loads((folder / "manifest.json").read_bytes())
    require(tuple(config["functions"]) == FUNCTIONS, "function order")
    require(digest(gzip.decompress((slot / "screen.rgb.gz").read_bytes())) == snapshot["after"], "RGB")
    values = Counter()
    uses, first, actions = Counter(), {}, Counter()
    current = None
    xy = (640, 400)
    seen = 0
    elapsed = 0
    checkpoint = None
    import hashlib
    journal = hashlib.sha256()
    with (folder / "journal.jsonl").open("rb") as file:
        while file.tell() < snapshot["offset"]:
            line = file.readline()
            require(line.endswith(b"\n"), "truncated journal")
            journal.update(line)
            row = json.loads(line)
            k = row["kind"]
            values[k] += 1
            require(row["us"] >= elapsed and row["step"] == values["live"], "clock")
            elapsed = row["us"]
            if k == "start":
                require(current is None or row["rgb"] == current, "restart display")
                current = row["rgb"]
            elif k == "manual":
                require(row["detached"], "uncleared copy")
                current = row["after"]
                xy = tuple(row.get("xy", xy))
            elif k == "settled":
                require(row["rgb"] == current, "boundary")
                current = row["after"]
            elif k == "checkpoint":
                require(current == row["after"], "checkpoint image")
                checkpoint = row
            elif k == "live":
                result = row["result"]
                a = row["applied"]
                require(a in ACTIONS and a == result["action"] and result["mode"] == config["arm"],
                        "action or arm")
                require(row["start_us"] <= row["applied_us"] <= row["captured_us"] <= elapsed, "clock order")
                require(row["rgb"] == current and (current != row["after"]) == row["changed"], "frame")
                current = row["after"]
                require(result["step"] == values["live"], "model step")
                xy, clipped, blocked = motion(xy, a)
                require(xy == tuple(row["xy"]) and clipped == row["clipped"]
                        and blocked == row["blocked"], "motion")
                event = row["event"]
                new = None
                if a == "click":
                    label = event["click"]
                    require(label in FUNCTIONS and type(event["used"]) is bool, "guest click")
                    if event["used"]:
                        bit = 1 << FUNCTIONS.index(label)
                        if not seen & bit:
                            new = label
                            first[label] = row["step"]
                        seen |= bit
                        uses[label] += 1
                elif a in ("a", "b"):
                    require(event == {"key": a}, "guest key")
                else:
                    require(not event, "unexpected event")
                require(row["seen"] == seen and row["new"] == new, "function count")
                actions[a] += 1
                for field in ("changed", "blocked", "clipped"):
                    values[field] += int(row[field])
                for field in ("growth", "changes", "spikes"):
                    values[field] += result[field]
                values["capture_us"] += row["us"] - row["start_us"]
                values["extra_reads"] += row["reads"] - 2
            else:
                require(k == "control", "unexpected entry")
        require(file.tell() == snapshot["offset"] and journal.hexdigest() == snapshot["journal"],
                "journal checksum")
        suffix = file.seek(0, 2) - snapshot["offset"]
    require(checkpoint and checkpoint["model"] == snapshot["files"]["model.ndm"]
            and checkpoint["guest"] == snapshot["files"]["vm.bin"], "pair mismatch")
    require(values["live"] == snapshot["step"] and current == snapshot["after"]
            and uses == snapshot["uses"] and seen == snapshot["seen"]
            and actions == snapshot["actions"] and xy == tuple(snapshot["xy"]), "state totals")
    for field in ("blocked", "changes", "growth", "spikes", "changed"):
        require(values[field] == snapshot[field], "counter " + field)
    require(values["manual"] == snapshot["interventions"], "mixed modes")
    return dict(arm=config["arm"], steps=values["live"], counts=values, actions=actions, uses=uses,
                first=first, seen=seen, model_seconds=values["live"] / 10, host_seconds=elapsed / 1e6,
                tick_hz=1e6 * values["live"] / max(1, values["capture_us"]),
                uncommitted_bytes=suffix, journal=snapshot["journal"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    print(json.dumps(audit(p.parse_args().folder), sort_keys=True))
