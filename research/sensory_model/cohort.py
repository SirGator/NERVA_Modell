"""Store each complete simulation on one line and validate one start at a time."""

import gzip
import json
import lzma
from argparse import ArgumentParser
from itertools import groupby
from pathlib import Path
from tempfile import NamedTemporaryFile

from sensory_organization.trials import collect, read, verify, write

# One sliding dictionary covers adjacent treatments with repeated trial histories.
FILTERS = [{"id": lzma.FILTER_LZMA2, "preset": 2, "dict_size": 16 * 1024**2}]


def records(path):
    if path.name.endswith(".json.gz"):
        yield from read(path)
    elif path.name.endswith(".jsonl.xz"):
        with lzma.open(path, "rb") as source:
            for row in source:
                yield json.loads(row)
    else:
        raise ValueError("use .jsonl.xz or a previous .json.gz archive")


def batches(rows):
    for n, items in groupby(rows, key=lambda a: a["description"]["seed"]):
        yield n, list(items)


def checked(rows, seeds, plans, revision, checker):
    engines = set()
    for expected, (seed, items) in zip(seeds, batches(rows), strict=True):
        if seed != expected:
            raise ValueError("unmatched or out-of-order start")
        verify(items, [seed], plans, revision=revision, checker=checker)
        engines.add(items[0]["description"]["engine"])
        if len(engines) > 1:
            raise ValueError("different engine for a later start")
        yield from items
    if not engines:
        raise ValueError("missing cohort")


def compact(folder, destination, seeds, plans):
    """Preserve each cache row verbatim, including traces, timing and provenance."""
    if not destination.name.endswith(".jsonl.xz"):
        raise ValueError("new experiments use .jsonl.xz")
    if not seeds or not plans or len(set(seeds)) != len(seeds):
        raise ValueError("missing or duplicate starts")

    def cache():
        for seed in seeds:
            for name in plans:
                data = gzip.decompress((folder / f"{name}-{seed}.json.gz").read_bytes())
                if b"\n" in data or not data:
                    raise ValueError("expected one canonical row per file")
                yield data + b"\n"

    if destination.exists():
        with lzma.open(destination, "rb") as previous:
            if any(a != b for a, b in zip(cache(), previous, strict=True)):
                raise ValueError("refusing to overwrite different evidence")
        return
    destination.parent.mkdir(exist_ok=True, parents=True)
    with NamedTemporaryFile(dir=destination.parent) as tmp:
        with lzma.open(tmp, "wb", filters=FILTERS) as out:
            for item in cache():
                out.write(item)
        tmp.flush()
        # Linking is atomic even when another process has the same destination.
        destination.hardlink_to(tmp.name)


def run(seeds, plans, analyze, rev, runner, checker):
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--estimates", required=True, type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", default=4, type=int)
    args = p.parse_args()
    if bool(args.binary) != bool(args.folder):
        p.error("specify both folder and binary")
    if args.binary:
        if not args.archive.name.endswith(".jsonl.xz"):
            p.error("new experiments use .jsonl.xz")
        info = collect(
            args.binary, args.folder, seeds, plans, args.jobs, revision=rev, runner=runner
        )
        print(json.dumps(info), flush=True)
        compact(args.folder, args.archive, seeds, plans)
    result = analyze(checked(records(args.archive), seeds, plans, rev, checker))
    write(args.estimates, result)
    for k, v in result["means"].items():
        print(json.dumps({"name": k, **v}))
