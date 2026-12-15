"""Detached, read-only assays of saved graphs. No guest or motor control."""

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from statistics import mean

from baby0.state import atomic, load
from ndm0.endpoints import visual
from selectivity.tables import write

from .analysis import check


def inner(data):
    """NDM1 v1 has an initial postcard byte vector containing a complete NDM0 v1 file."""
    check(data.startswith(b"NDM1\x01"), "outer version")
    size = 0
    for i, octet in enumerate(data[13:17]):
        size |= (octet & 127) << (7 * i)
        if octet < 128:
            offset = 14 + i
            block = data[offset : offset + size]
            check(len(block) == size and block.startswith(b"NDM0\x01"), "inner version")
            return block
    raise ValueError("unexpected nested state length")


def probe(folder, binary, pair):
    check(pair["slot"] in ("a", "b"), "invalid slot")
    data = (folder / pair["slot"] / "model.ndm").read_bytes()
    check(
        hashlib.sha256(data).hexdigest() == pair["files"]["model.ndm"],
        "non-matching snapshot",
    )
    result = json.loads(
        subprocess.run(
            [binary], input=inner(data), timeout=30, capture_output=True, check=True
        ).stdout
    )
    check(result["at"] == 100000 * pair["step"], "assay clock")
    return {
        "step": pair["step"],
        "sha256": pair["files"]["model.ndm"],
        "probe_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
        "journal": pair["journal"],
        "interventions": pair["interventions"],
        "result": result,
    }


def supported(r, i):
    return bool(r["motor"][i] and not r["cut"][i] and r["motor"][i] == r["sham"][i])


def compare(records):
    reference = records[0]["result"]
    templates = list(map(set, reference["motor"]))
    rows = []
    for record in records:
        now = record["result"]
        hits, comparisons, similarities = 0, 0, []
        for i, t in enumerate(templates):
            if not supported(reference, i):
                continue
            comparisons += 1
            score, _, ok = visual(set(now["motor"][i]), templates, i)
            hits += int(supported(now, i) and ok)
            similarities.append(float(score))
        rows.append(
            {
                "step": record["step"],
                "edges": now["edges"],
                "nonempty": sum(map(bool, now["motor"])),
                "supported": sum(supported(now, i) for i in range(7)),
                "baseline_supported": comparisons,
                "strict": hits,
                "jaccard": mean(similarities) if similarities else None,
                "interventions": record["interventions"],
            }
        )
    return rows


def follow(folder, binary, destination, once):
    destination.mkdir(exist_ok=True, parents=True)
    records = [load(p) for p in sorted(destination.glob("probe-*.json"))]
    last = records[-1]["step"] if records else 0
    while True:
        if (folder / "current.json").is_file():
            pair = load(folder / "current.json")
            if pair["step"] > last:
                observation = probe(folder, binary, pair)
                last = pair["step"]
                atomic(destination / f"probe-{last:08}.json", observation, durable=True)
                records.append(observation)
                write(destination / "responses.csv", compare(records))
                print(last, observation["sha256"], flush=True)
        if last == 864000 or once:
            break
        if (folder / "session.json").exists() and not load(folder / "session.json")[
            "running"
        ]:
            break
        time.sleep(20)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("binary", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    follow(args.folder, args.binary, args.destination, args.once)
