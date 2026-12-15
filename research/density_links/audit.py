"""Check that each physical session has a second matching Rust output."""

import argparse
import shutil
from pathlib import Path

from link_learning.analysis import check
from neural_scaling import runner as lab
from selectivity.tables import write

from .effects import read
from .study import SERIES


def archive(folder, recheck, retry):
    dest = folder / "replay"
    dest.mkdir()
    new = []
    for group in ("screen", "one", "two"):
        for here in (recheck / group, retry / group):
            if not here.exists():
                continue
            manifest = lab.load(here / "manifest.json.gz")
            failures = lab.load(here / "failures.json")
            label = here.parent.name + "-" + group
            shutil.copyfile(here / "manifest.json.gz", dest / (label + ".json.gz"))
            if failures:
                lab.save(dest / (label + "-limits.json"), failures)
            for s in manifest["jobs"]:
                r = lab.load(here / (s["id"] + ".json.gz"))
                if s["id"] in failures:
                    check(r["cost"] == failures[s["id"]], "missing abort")
                    continue
                check(
                    not r["cost"].get("reason")
                    and r["output_sha"] == lab.digest(r["result"])
                    and r["spec"] == s,
                    "bad replay",
                )
                new.append(
                    dict(
                        id=s["id"],
                        request=r["request_sha"],
                        output=r["output_sha"],
                        series=label,
                        **r["cost"],
                    )
                )
    write(dest / "complete.csv.gz", new)


def verify(folder):
    expected = {
        r["id"]: (r["request"], r["output"]) for group in SERIES for r in read(folder / group, "runs")
    }
    seen = {}
    for archive_name in ("initial", "replay"):
        for r in read(folder / archive_name, "complete"):
            check(r["id"] not in seen, "duplicate verification")
            seen[r["id"]] = (r["request"], r["output"])
    check(seen == expected and len(seen) == 1587, "replay mismatch")
    print(len(seen), "matching input/output pairs")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--collect", nargs=2, type=Path, metavar=("RECHECK", "RETRY"))
    args = p.parse_args()
    if args.collect:
        archive(args.folder, *args.collect)
    verify(args.folder)
