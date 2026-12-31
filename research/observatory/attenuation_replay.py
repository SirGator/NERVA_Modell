"""Short offline continuations from four sealed free01 states. Never emit guest commands."""

import json
import subprocess
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from . import journal
from .line_history import read
from .live import physical_channels

BINARY = Path("target/desktop-observer/release/examples/observe")
AGES = (2853, 14853, 26853, 38853)
N = 200
PREFIX = (
    "39d75a0078980dbfbb76dbeb2e501441ec1927b6625f4feb3b7cdee6fbff9abb",
    "cc1cb64f2322b5f7db88a7904ef1c5b89fb865164a6e6a0a99585705377ec86f",
    "0e8d514d8153f44e8f0d39c4a34351176b91be8ff41b2c70c277d71215e3099b",
    "c04ea5a48281a5a9a9496c0517841ca492abadabade9fb6f8b9200abb317dfb7",
)


def prefix(folder, index):
    with (folder / "journal.jsonl").open("rb") as stream:
        lines = list(islice(stream, N))
    if len(lines) != N or sha256(b"".join(lines)).hexdigest() != PREFIX[index]:
        raise ValueError("recorded continuation changed")
    return [json.loads(line) for line in lines]


def validate(row, result, layout):
    live = result["intact"]
    if (
        row["identical"] is not True
        or any(
            live[k] != row[k]
            for k in ("start", "end", "motor", "keys", "formed", "removed", "feedback", "copies")
        )
        or sum(live["core"]) != sum(v[0] for v in row["regions"][1:9])
        or live["core_homeostasis"] != sum(v[3] for v in row["regions"][1:9])
        or physical_channels("desktop-peak", layout, live) != row["sent"]
    ):
        raise ValueError(f"unmodified continuation diverged at {row['i']}")


def one(index, root, output, binary, folders, meta, paths):
    child = root / "guarded" / f"segment-{index + 2:04d}"
    src = meta[index]
    donor = 3 if not index else 0
    following = read(child / "meta.json")
    header = read(child / "header.json.gz")
    if (
        following["parent_hash"] != journal.fingerprint(folders[index] / "meta.json")
        or following["binary"] != src["binary"]
        or following["config"] != src["config"]
        or following.get("new_environment")
        or following["mode"] != "desktop-peak"
    ):
        raise ValueError("wrong recording source")
    pending = journal.native_feedback(src, header)
    blocked = src["native"].get("last_blocked_motion")
    records = prefix(child, index)
    rows = []
    with (
        TemporaryDirectory() as work,
        subprocess.Popen(
            [BINARY, "--attenuation"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
        ) as proc,
    ):

        def query(request):
            proc.stdin.write(journal.compact(request).encode() + b"\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("offline observer stopped")
            return json.loads(line)

        try:
            setup = query(
                {"source": str(paths[index]), "donor": str(paths[donor]), "settings": src["config"]}
            )
            if (
                setup["framework"] != src["framework_revision"]
                or setup["start"] != AGES[index] * 50000 + 1
                or setup["donor"] != AGES[donor] * 50000 + 1
            ):
                raise ValueError("different engine or time")
            path = Path(work) / "input.ppm"
            for i, r in enumerate(records):
                if (
                    r["phase"] != 0
                    or r["i"] != i
                    or r["executed"] != pending
                    or r.get("blocked_feedback") != blocked
                ):
                    raise ValueError("changed feedback or phase")
                journal.restore_frame(child, r["image"], path)
                data = query(journal.observation(path, pending, blocked))
                validate(r, data, header["keys"])
                rows.append(data)
                pending, blocked = r["sent"], r.get("blocked_motion")
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("failed replay")
        finally:
            if proc.poll() is None:
                proc.terminate()
    if (
        journal.fingerprint(BINARY) != binary
        or prefix(child, index) != records
        or any(journal.fingerprint(paths[i]) != meta[i]["native"]["sha256"] for i in (index, donor))
    ):
        raise ValueError("input changed during replay")
    journal.store(
        output / f"age-{index + 1}.json.gz",
        {
            "source": src["native"]["sha256"],
            "donor": meta[donor]["native"]["sha256"],
            "prefix": PREFIX[index],
            "binary": binary,
            "setup": setup,
            "rows": rows,
            "layout": header["keys"],
        },
    )
    print("verified", AGES[index], len(rows), flush=True)


def run(root, output):
    root = root.resolve()
    if output.resolve().is_relative_to(root):
        raise ValueError("keep output outside of the original series")
    folders = [root / "guarded" / f"segment-{n:04d}" for n in range(1, 5)]
    meta = [journal.validated(p) for p in folders]
    paths = []
    for i, (folder, m) in enumerate(zip(folders, meta, strict=True)):
        if (
            m["config"] != meta[0]["config"]
            or m["native"]["offset"] != AGES[i]
            or i
            and m["parent_hash"] != journal.fingerprint(folders[i - 1] / "meta.json")
        ):
            raise ValueError("different development history")
        paths.append(journal.native_input(folder, m, observer=root / "bin/observe"))
    output.mkdir(parents=True, mode=0o700)
    binary = journal.fingerprint(BINARY)
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = [pool.submit(one, i, root, output, binary, folders, meta, paths) for i in range(4)]
        for t in tasks:
            t.result()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
