"""Recompute the published tables, or additionally compare a new run."""

import argparse
import csv
import gzip
import itertools
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from .contacts import reconstruct
from .follow import jobs
from .metrics import compare, row_summary, write_tables
from .study import HERE, check, check_anchor, checksum, design, get, lab

DATA = HERE / "results"


def read(path):
    if path.suffix == ".gz":
        return gzip.decompress(path.read_bytes())
    return path.read_bytes()


def postcard_integer(value):
    """Unsigned postcard variable length encoding, independent of Rust."""
    while value >= 128:
        yield (value & 127) | 128
        value >>= 7
    yield value


def spike_log(data):
    payload = bytearray(postcard_integer(len(data["ticks"])))
    pending = None
    for phase in ("ticks", "probes"):
        for t in data[phase]:
            spikes = t["spikes"]
            copies = [(dt, i) for dt, i in spikes if 249 <= i < 256]
            expected = [] if pending is None else [(1, 249 + pending)]
            check(copies == expected, "copy inconsistent with preceding action")
            check(
                all(0 <= i < data["job"]["n"] and 0 <= dt <= 100000 for dt, i in spikes),
                "spike range",
            )
            check(all(a[0] <= b[0] for a, b in itertools.pairwise(spikes)), "time reversal")
            last = max((dt for dt, i in spikes if 242 <= i < 249), default=None)
            motors = [i - 242 for dt, i in spikes if dt == last and 242 <= i < 249]
            issued = motors[0] if len(motors) == 1 else None
            check(issued == t["issued"], "motor selection inconsistent with spikes")
            if phase == "ticks":
                pending = issued
                payload.extend(postcard_integer(len(spikes)))
                for t0, cell in spikes:
                    payload.extend(postcard_integer(t0))
                    payload.extend(postcard_integer(cell))
        # Last issued action is not executed during the optical assay.
        pending = None
    h = 0xCBF29CE484222325
    for value in payload:
        h = ((h ^ value) * 0x100000001B3) & ((1 << 64) - 1)
    check(h == data["first_second"], "spike digest")


def audit(folder, fresh, contacts, replay):
    prefix = "fresh_" if fresh else ""
    records = lab.load(folder / (prefix + "raw.json.gz"))
    costs = list(csv.DictReader(read(folder / (prefix + "costs.csv")).decode().splitlines()))
    tables = defaultdict(list)
    completed = set()
    serial = 0
    binary = lab.load(folder / "ladder.json.gz")["binary"]
    for stage in ("fresh",) if fresh else ("ladder", "controls", "repeat"):
        m = lab.load(folder / (stage + ".json.gz"))
        expected = jobs() if fresh else design(stage)
        check(m["jobs"] == expected and m["binary"] == binary, "manifest changed")
        for key, j in expected.items():
            data = records[key]
            cost = costs[serial]
            serial += 1
            for field in cost:
                if field not in ("stage", "arm", "sha", "reason"):
                    cost[field] = int(cost[field])
            check(cost["stage"] == stage and cost["exit"] == 0 and not cost["reason"], "exit")
            check(all(cost[k] == v for k, v in j.items()), "cost assigned to wrong request")
            check(0 < cost["peak_kib"] <= m["address_limit_mib"] * 1024, "memory limit")
            check(cost["sha"] == lab.digest(data) and data["job"] == j, "request or data changed")
            tables["costs.csv"].append(cost)
            if replay:
                check(get(replay, stage, j)["data"] == data, "replay mismatch " + key)
            if stage == "repeat":
                check(key in completed, "unpaired repeat")
                continue
            check(key not in completed, "duplicate job")
            completed.add(key)
            spike_log(data)
            if j["seed"] == 85101:
                check_anchor(data)
            tables["sessions.csv"].append(row_summary(data, tables))
    check(serial == len(costs) and set(records) == completed, "job count")
    compare(tables, fresh)
    if contacts:
        tables["contacts.csv.gz"] = reconstruct(records)
    del tables["costs.csv"]
    with TemporaryDirectory() as tmp:
        write_tables(Path(tmp), tables, prefix)
        for file in tables:
            check(
                read(folder / (prefix + file)) == read(Path(tmp) / (prefix + file)),
                "difference " + prefix + file,
            )
    print("verified", prefix + "raw.json.gz", len(completed), "sessions", serial, "launches")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--folder", type=Path, default=DATA)
    p.add_argument("--contacts", action="store_true")
    p.add_argument("--replay", type=Path)
    args = p.parse_args()
    for artifact, sha in lab.load(args.folder / "analysis.json").items():
        check(checksum(HERE / artifact) == sha, "analysis source " + artifact)
    for is_new in (False, True):
        audit(args.folder, is_new, args.contacts, args.replay)
