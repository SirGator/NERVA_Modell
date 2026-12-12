"""Check a growing journal on an independent unobserved model; never connect to the guest."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import time

from . import journal
from .serve import Log


def check(source, dest, timeout):
    os.umask(0o077)
    metadata = json.loads((source / "meta.json").read_text())
    if metadata["parent"] or metadata["binary"] != journal.fingerprint():
        raise ValueError("use a fresh recording and its original model binary")
    dest.mkdir()
    settings = dict(metadata["config"], bare=True, verify=False)
    n = metadata["steps"] * len(metadata["apps"])
    log = Log(source / "journal.jsonl")
    started = time.monotonic()
    results = []
    with journal.process(settings) as (_, query, _), tempfile.TemporaryDirectory() as temp:
        frame = Path(temp) / "mirror.ppm"
        previous = None
        for i in range(n):
            deadline = time.monotonic() + timeout
            while log.count() <= i:
                if time.monotonic() > deadline:
                    raise TimeoutError("no complete record")
                time.sleep(0.25)
            row, = json.loads(log.range(i, i))
            if row["i"] != i:
                raise ValueError("gap in journal")
            if previous != row["image"]:
                journal.restore_frame(source, row["image"], frame)
                previous = row["image"]
            observed = query(dict(frame=str(frame), feedback=row["executed"]))
            mismatch = [field for field in ("keys", "motor", "start", "end") if observed[field] != row[field]]
            results.append(dict(i=i, input=row["image"], executed=row["executed"],
                                mismatch=mismatch, observed=observed))
            journal.store(dest / "checks.json.gz", results)
            print(i, observed["model_us"], mismatch, flush=True)
            if mismatch:
                raise ValueError("unobserved replay changed")
    deadline = time.monotonic() + timeout
    while not json.loads((source / "meta.json").read_text()).get("completed"):
        if time.monotonic() > deadline:
            raise TimeoutError("no final metadata")
        time.sleep(0.25)
    final = journal.validated(source)
    if final["config"] != metadata["config"] or final["binary"] != metadata["binary"]:
        raise ValueError("source changed")
    for row, check in zip(journal.entries(source), results, strict=True):
        if (row["image"] != check["input"] or row["executed"] != check["executed"]
                or any(row[k] != check["observed"][k] for k in ("keys", "motor", "start", "end"))):
            raise ValueError("source changed")
    journal.store(dest / "report.json", dict(checked=n, elapsed=time.monotonic()-started,
                  journal=final["journal_sha256"], binary=final["binary"], settings=settings))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--timeout", type=float, default=900)
    args = parser.parse_args()
    check(args.source, args.dest, args.timeout)
