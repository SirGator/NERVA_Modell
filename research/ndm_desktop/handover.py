"""Audit control ownership separately from autonomous trials. No frame or text export."""

import argparse
import json
from pathlib import Path

from .archive import check
from .model import digest
from .vm import ACTIONS


def extract(path):
    payload = (path / "journal.jsonl").read_bytes()
    source = [json.loads(row) for row in payload.splitlines()]
    check(source[0]["batch"] is False and source[-1]["kind"] == "stop", "need a complete operator run")
    trace = []
    for row in source:
        kind = row["kind"]
        item = {"kind": kind, "us": row["us"]}
        if kind == "live":
            # 'pending' inside the model is the intended motor copy, never a delivery receipt.
            item.update(
                step=row["result"]["step"],
                intended=row["result"]["action"],
                applied=row["applied"],
                captured_us=row["captured_us"],
                xy=row["xy"],
            )
        elif kind == "control":
            item["state"] = row["state"]
        elif kind == "manual":
            item.update(applied=row["action"], xy=row["xy"])
        elif kind == "text":
            item.update(length=row["length"])
        else:
            continue
        trace.append(item)
    return {"journal_sha256": digest(payload), "trace": trace}


def audit(trace):
    owner = "pause"
    counter = 0
    transitioned = 0
    previous = (640, 400)
    summary = {"requests": 0, "suppressed": 0, "manual": 0}
    for item in trace:
        kind = item["kind"]
        if kind == "control":
            owner = item["state"]
            transitioned = item["us"]
        elif kind == "manual":
            check(owner == "take" and item["applied"] in ACTIONS, "manual conflict")
            summary["manual"] += 1
        elif kind == "text":
            check(owner in ("take", "pause"), "unexpected operator text")
        elif kind == "live":
            counter += 1
            check(item["step"] == counter and item["intended"] in ACTIONS, "out-of-order request")
            summary["requests"] += 1
            if owner == "run":
                check(item["applied"] == item["intended"], "model output changed")
            else:
                check(item["captured_us"] <= transitioned <= item["us"], "request after pause")
                check(item["applied"] is None and tuple(item["xy"]) == previous, "stale actuation")
                summary["suppressed"] += 1
        if "xy" in item:
            previous = tuple(item["xy"])
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--extract", type=Path, help="local operator folder for first extraction only")
    args = parser.parse_args()
    if args.extract:
        data = extract(args.extract)
        audit(data["trace"])
        with args.trace.open("x") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
    print(audit(json.loads(args.trace.read_text())["trace"]))
