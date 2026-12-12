"""Check binary continuation on a recorded trajectory, without a guest.

An archival replay is a diagnostic reproduction, never a new live trial.
Compare every measured model field except CPU time. Require byte-identical
end states, including queued events and local learning traces.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
import os
from pathlib import Path
import tempfile

from . import journal


def check(source, target, split):
    os.umask(0o077)
    meta = journal.validated(source)
    rows = list(journal.entries(source))
    if (len(rows) != meta["observations"] or not 0 < split < len(rows)
            or not meta["config"]["verify"]):
        raise ValueError("use a complete run with a checked twin and an internal split")
    start, offset, pending = None, 0, []
    if meta["parent"]:
        parent = Path(meta["parent"])
        if journal.fingerprint(parent / "meta.json") != meta["parent_hash"]:
            raise ValueError("source changed")
        old = journal.validated(parent)
        if old.get("native") is None or old["config"] != meta["config"]:
            raise ValueError("continuations require a matching native source")
        start = journal.native_input(parent, old)
        offset, pending = old["native"]["offset"], old["native"]["last_sent"]
    target.mkdir(parents=True)
    mid = target / "partial.nvm"

    def part(first, end, output, restore=None):
        with journal.process(meta["config"], load_model=restore or start, save_model=output) as (head, query, _), \
                tempfile.TemporaryDirectory() as work:
            if head.get("offset", 0) != offset + first:
                raise ValueError("unexpected offset")
            if not first:
                with gzip.open(source / "header.json.gz") as header:
                    if head != json.load(header):
                        raise ValueError("initial structure changed")
            previous = rows[first-1]["sent"] if first else pending
            image = None
            path = Path(work) / "camera.ppm"
            for row in rows[first:end]:
                i = row["i"]
                if row["executed"] != previous:
                    raise ValueError(f"invalid action copy at {i}")
                if image != row["image"]:
                    image = row["image"]
                    journal.restore_frame(source, image, path)
                result = query(dict(frame=str(path), feedback=previous))
                previous = row["sent"]
                with gzip.open(source / "windows" / f"{i}.json.gz") as window:
                    detail = json.load(window)
                for k, v in result.items():
                    if k != "model_us" and v != (detail[k] if k in detail else row[k]):
                        raise ValueError(f"replay changed {k} at {i}")
                if not result["identical"]:
                    raise ValueError("twin diverged")

    def restart():
        part(0, split, mid)
        part(split, len(rows), target / "restarted.nvm", mid)

    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(restart)
        part(0, len(rows), target / "continuous.nvm")
        future.result()
    digest = journal.fingerprint(target / "continuous.nvm")
    if journal.fingerprint(target / "restarted.nvm") != digest:
        raise ValueError("restored and continuous end states differ")
    if "native" in meta and digest != meta["native"]["sha256"]:
        raise ValueError("live and replayed end states differ")
    report = dict(source=meta["journal_sha256"], binary=journal.fingerprint(),
                  original_binary=meta["binary"], offset=offset, split=split, count=len(rows), final=digest,
                  live_state_checked="native" in meta, last_sent=rows[-1]["sent"],
                  bytes=(target / "continuous.nvm").stat().st_size)
    journal.store(target / "report.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--split", required=True, type=int)
    args = parser.parse_args()
    print(check(args.source, args.target, args.split))
