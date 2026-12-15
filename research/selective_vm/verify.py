"""Verify the two portable archives. Optional local replay reads files, never a VM."""

import argparse
from pathlib import Path

from neural_scaling.metrics import read
from neural_scaling.runner import digest, load
from observatory import journal

from .capture import PAIRS, VIEWS
from .extract import audit, compare, require
from .history import signature
from .supplement import RESULTS, novel_raw, overlap


def table(name, rows):
    actual = read(RESULTS / name)
    require(actual == [{k: str(v) for k, v in row.items()} for row in rows], name)


def per_view(bank, previous):
    """External diagnostics only. Translation is never applied to model inputs."""
    rows = []
    for group, archive in previous.items():
        exact = {r[2] for bundle in archive for r in bundle["rows"]}
        shifted = {r[3] for bundle in archive for r in bundle["rows"]}
        for j, view in enumerate(VIEWS):
            packets = [signature((None, None), r["changes"]) for data in bank.values() for r in data[j::3]]
            rows.append(
                {
                    "reference": group,
                    "view": view,
                    "n": len(packets),
                    "exact": sum(r[2] in exact for r in packets),
                    "translated": sum(r[3] in shifted for r in packets),
                }
            )
    return rows


def verify(raw=None):
    banks = []
    for key, meta, summary in (
        ("bank", "evidence", "manifest"),
        ("novel", "novel_evidence", "novel_manifest"),
    ):
        path = RESULTS / f"{key}.json.gz"
        packets = load(path)
        evidence = load(RESULTS / f"{meta}.json.gz")
        checks = load(RESULTS / f"{summary}.json")
        require(journal.fingerprint(path) == checks["sha256"], "archive changed")
        require(
            digest(packets) == checks["payload"] and digest(evidence) == checks["evidence"],
            "changed inputs",
        )
        banks.extend((packets, evidence))
    first, first_meta, novel, novel_meta = banks
    histories = load(RESULTS / "previous.json.gz")
    original = load(RESULTS / "history.json.gz")
    checks = load(RESULTS / "novel_manifest.json")
    require(digest(histories) == checks["previous"], "historical records")
    require(digest(original) == load(RESULTS / "manifest.json")["history"], "historical pairs")
    require(
        digest(first) == checks["first"] and digest(first_meta) == checks["first_evidence"],
        "mismatched runs",
    )
    table("audit.csv", compare(first, first_meta, original))
    rows, blocks = overlap(first, first_meta, novel, novel_meta, histories)
    table("novel_audit.csv", rows)
    table("overlap.csv", blocks)
    table("novel_by_view.csv", per_view(novel, histories))
    if raw is not None:
        for family, pair in PAIRS.items():
            fresh, evidence = audit(raw / "first", family, pair)
            require(
                fresh == first[str(family)] and digest(evidence) == digest(first_meta[str(family)]),
                "base replay",
            )
        extra, metadata = novel_raw(raw / "novel", first_meta)
        require(extra == novel and digest(metadata) == digest(novel_meta), "changed display replay")
        print("72 native encodings and full RGB frame comparisons matched.")
    print("Both archives and all historical comparisons verified.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path)
    verify(p.parse_args().raw)
