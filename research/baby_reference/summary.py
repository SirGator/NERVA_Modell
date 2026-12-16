"""Descriptive blocks of the sealed reference. Never export frames, states or text."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

from baby0.audit import audit
from baby0.vm import ACTIONS, DIRECTIONS

from .archive import check, packet


def summary(folder):
    report = audit(folder)
    check(report == packet(folder / "audit.json") and report["uncommitted_bytes"] == 0,
          "audit not reproducible")
    with (folder / "ndm1").open("rb") as f:
        binary = hashlib.file_digest(f, "sha256").hexdigest()
    check(binary == packet(folder / "manifest.json")["environment"]["binary"], "binary checksum")
    check(not report["counts"].get("manual"), "not an uninterrupted model-only trial")
    total = set()
    rows = []
    previous = None
    with (folder / "journal.jsonl").open("rb") as f:
        for line in f:
            event = json.loads(line)
            if event["kind"] != "live":
                continue
            step = event["step"]
            if step % 6000 == 1:
                counts = Counter()
                local = set()
                functions = set()
            action, image = event["applied"], event["after"]
            counts[action] += 1
            counts["moves"] += int(action in DIRECTIONS)
            counts["blocked"] += int(event["blocked"])
            counts["changed"] += int(event["changed"])
            counts["new"] += int(image not in total)
            local.add(image)
            total.add(image)
            if event["event"].get("used"):
                fn = event["event"]["click"]
                functions.add(fn)
                if fn == "write":
                    counts["writes"] += 1
                    counts["writes_visible"] += int(event["changed"])
            if previous and previous["applied"] in DIRECTIONS:
                kind = "blocked" if previous["blocked"] else "moved"
                counts[f"after_{kind}"] += 1
                counts[f"repeat_{kind}"] += int(previous["applied"] == action)
            previous = event
            if step % 6000 == 0 or step == report["steps"]:
                rows.append(dict(
                    end_step=step, steps=sum(counts[a] for a in ACTIONS),
                    **{a: counts[a] for a in ACTIONS},
                    **{k: counts[k] for k in (
                        "moves", "blocked", "changed", "new", "writes", "writes_visible",
                        "after_blocked", "repeat_blocked", "after_moved", "repeat_moved"
                    )},
                    distinct=len(local), distinct_total=len(total),
                    functions=len(functions), functions_total=event["seen"].bit_count(),
                    contacts=event["result"]["edges"]
                ))
    check(sum(r["steps"] for r in rows) == report["steps"], "incomplete blocks")
    return rows


def encode(rows):
    stream = io.StringIO()
    table = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    table.writeheader()
    table.writerows(rows)
    return stream.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    text = encode(summary(args.folder))
    if args.check:
        check(text == args.check.read_text(), "aggregation changed")
    else:
        print(text, end="")
