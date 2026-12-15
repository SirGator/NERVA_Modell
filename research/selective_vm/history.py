"""Fingerprint historical controlled frame pairs for external overlap checks."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from generalization import native
from neural_scaling.runner import digest, load, save
from observatory import journal
from sensory_field.inputs import BINARY

from .capture import ARCHIVE
from .extract import HISTORY, records, require


def signature(frames, changes):
    if not changes:
        return [*frames, digest(changes), digest(changes)]
    left = min(j % 1280 for j, _ in changes)
    top = min(j // 1280 for j, _ in changes)
    translated = [[j - left - top * 1280, c] for j, c in changes]
    return [*frames, digest(changes), digest(translated)]


def collect(folder):
    source = folder / "journal.jsonl"
    meta = load(folder / "meta.json")
    key = journal.fingerprint(source)
    require(meta["hashes"]["journal.jsonl"] == key, "historical journal changed")
    by_frame = {}
    rows = []
    with TemporaryDirectory() as work, native.process(BINARY, folder, Path(work)) as send:
        for record in records(source):
            pair = tuple(record["frames"])
            if pair not in by_frame:
                encoded = send("encode", frames=pair)
                require((encoded["width"], encoded["height"]) == (1280, 800), "historical geometry")
                by_frame[pair] = signature(pair, encoded["stimulus"]["changes"])
            rows.append(by_frame[pair])
    print(folder.name, len(rows), flush=True)
    return {"source_sha": key, "rows": rows}


def historical(root):
    older = {
        "lr0071": [collect(HISTORY.parent)],
        "lr0073": [
            collect(HISTORY.parents[2] / "Sensorik-01" / s) for s in ("still", "optics", "pairs", "live")
        ],
    }
    # Re-encode the LR-0074 recordings from the archived physical order.
    previous = load(ARCHIVE / "evidence.json.gz")
    from neural_scaling.debian import COHORTS, VIEWS

    bank = load(ARCHIVE / "bank.json.gz")
    rows = []
    for family, bundle in previous.items():
        labels = COHORTS[int(family)]
        order = [(v, k) for k in labels for v in VIEWS] + [
            ("move", s)
            for s in (
                labels[0:2],
                labels[2:4],
                labels[0] + " ",
                " " + labels[1],
                labels[2] + " ",
                " " + labels[3],
            )
        ]
        frames = {(r["view"], r["item"]): r["frames"] for r in bundle["trials"]}
        for k, packet in zip(order, bank[family], strict=True):
            rows.append(signature(frames[k], packet["changes"]))
    older["lr0074"] = [{"source_sha": digest([previous, bank]), "rows": rows}]
    save(root, older)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    historical(p.parse_args().file)
