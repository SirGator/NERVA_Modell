"""Publish checksums and cross-check measured inputs to LR-0071 without shipping guest images."""
import argparse
import csv
import json
from pathlib import Path

from observatory import journal
from .audit import check, schedule
from .debian import verify

STAGES = ("course", "replication", "effects", "competition", "early", "holdout")


def export(root, results, dest):
    records = {}
    for stage in STAGES:
        source = root / stage
        meta = verify(source)
        rows = list(csv.DictReader((results / f"{stage}.csv").read_text().splitlines()))
        check(len(rows) == len(schedule(stage)), "missing behavioral data")
        check(meta["iso"] == verify(root / "optics")["iso"], "different Debian image")
        if stage != "course":
            check(meta["origin"] == records["course"]["archive"], "different course")
        records[stage] = dict(archive=journal.fingerprint(source / "meta.json"), observer=meta["binary"],
                              checkpoints={key: entry["sha"] for key, entry in meta["states"].items()},
                              trials=len(rows), matched=sum(int(row["matched_start"]) for row in rows))
    for stage in ("optics", "legacy", "retrieval"):
        records[stage] = dict(archive=journal.fingerprint(root / stage / "meta.json"))
    legacy = json.loads((root / "legacy/meta.json").read_text())
    check(legacy["inputs"] == records["optics"]["archive"], "changed optical study")
    records["legacy"].update(observer=legacy["observer"], state=legacy["state"])
    # The inhibition-free run supplies the enlarged correct second effect.
    rows = list(csv.DictReader((results / "replication.csv").read_text().splitlines()))
    def second(view, arm, fault):
        row, = [r for r in rows if (r["view"], r["arm"], r["fault"], r["cue"]) == (view, arm, fault, "q")]
        return float(row["agreements"].split()[1])
    wrong = second("base", "learn", "v")
    correct = second("zoom", "open", "none")
    check(abs(wrong - .994147) <= 1e-6 and abs(correct - .986731) <= 1e-6,
          "LR-0071 measurement intervals changed")
    values = dict(iso=verify(root / "optics")["iso"], stages=records, wrong=wrong, correct=correct,
                  tables={p.name: journal.fingerprint(p) for p in sorted(results.glob("*.csv"))})
    with dest.open("x") as f:
        print(json.dumps(values, indent=2, sort_keys=True), file=f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "results", "dest"):
        parser.add_argument(name, type=Path)
    export(**vars(parser.parse_args()))
