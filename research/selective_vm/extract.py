"""Lossless Debian frame encoding and independent full-frame verification for LR-0078."""

import argparse
import json
import random
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from generalization import native
from neural_scaling.metrics import csv_write
from neural_scaling.runner import digest, load, save
from observatory import journal
from sensory_field.inputs import BINARY

from .capture import ARCHIVE, LAB, PAIRS, VIEWS, debian, references

HISTORY = (
    LAB.parents[1]
    / "Messungen/Beobachtung/20261212/DebianEntwicklung/Generalisierung-01/optics/journal.jsonl"
)


def require(condition, name):
    if not condition:
        raise ValueError(name)


def records(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def frame(folder, code):
    with Image.open(folder / "frames" / (code + ".png")) as image:
        require(image.size == (1280, 800) and image.mode == "RGB", "unexpected frame")
        return np.asarray(image, dtype=np.int16)


def checked_difference(folder, pair, changes):
    a, b = (frame(folder, s) for s in pair)
    delta = b - a
    y, x = np.where(np.any(delta != 0, axis=2))
    require(len(x) > 0, "no effect")
    expected = [[int(row * 1280 + col), delta[row, col].tolist()] for row, col in zip(y, x, strict=True)]
    require(changes == expected, "native encoding differs from physical delta")
    return int(x.min()), int(y.min()), int(x.max()), int(y.max())


def audit(root, family, pair):
    folder = root / str(family)
    refs, prior = references()
    meta = debian.verify(folder)
    require(meta["iso"] == prior["iso"] and meta["snapshot"] == prior["snapshot"], "changed lab setup")
    require(meta["views"] == {k: prior["views"][k] for k in VIEWS}, "unexpected view")
    require(sorted(meta["devices"]) == sorted(prior["devices"]), "unexpected devices")
    require(meta["seed"] == 780000 + family, "order seed")
    rng = random.Random(meta["seed"])
    order = [(v, k) for v in VIEWS for k in rng.sample(pair, len(pair))]
    trials = records(folder / "journal.jsonl")
    require([(r["view"], r["item"]) for r in trials] == order, "wrong recording order")
    actions = records(folder / "actions.jsonl")
    require(all(a["origin"] == "extern" for a in actions), "non-lab action")
    keys = [a["values"] for a in actions if a["type"] == "keys" and a["values"]]
    expected = []
    for i, (v, k) in enumerate(order):
        if v == "zoom" and order[i - 1][0] != v:
            expected.append(["ctrl", "shift", "equal"])
        expected.extend([["spc"], ["ctrl", "u"], [k], ["ctrl", "u"]])
    require(keys == expected, "unexpected key sequence")
    clock = records(folder / "clock.jsonl")
    require(clock and all(r["fps"] == 10 for r in clock), "unexpected recorder settings")
    frames = {(r["view"], r["item"]): r["frames"] for r in trials}
    require(all(frames[v, k][0] == refs[v] for v, k in frames), "changed empty desktop")
    require(len({b for a, b in frames.values()}) == len(order), "non-unique effect")
    packets = []
    bounds = []
    with TemporaryDirectory() as work, native.process(BINARY, folder, Path(work)) as send:
        for glyph in pair:
            for v in VIEWS:
                image_pair = frames[v, glyph]
                answer = send("encode", frames=image_pair)
                require((answer["width"], answer["height"]) == (1280, 800), "screen geometry")
                packet = answer["stimulus"]
                bounds.append(checked_difference(folder, image_pair, packet["changes"]))
                packets.append(packet)
    meta["clock"] = {"start": clock[0]["start"], "last": clock[-1]["captured"], "samples": len(clock)}
    return packets, {"recording": meta, "trials": trials, "bounds": bounds}


def compare(bank, evidence, history):
    require(set(bank) == set(evidence) == {str(k) for k in PAIRS}, "families")
    previous = load(ARCHIVE / "bank.json.gz")
    previous_delta = {digest(s["changes"]) for packets in previous.values() for s in packets}
    previous_signs = {
        r["item"] for bundle in load(ARCHIVE / "evidence.json.gz").values() for r in bundle["trials"]
    }
    still = load(LAB / "sensory_field/results/still.json.gz")
    earlier = {digest(r["stimulus"]["changes"]) for r in still["inputs"]}
    rows = []
    for family, pair in PAIRS.items():
        packets = bank[str(family)]
        session = evidence[str(family)]
        frames = {(r["view"], r["item"]): r["frames"] for r in session["trials"]}
        require(len(packets) == 6, "packet count")
        for index, packet in enumerate(packets):
            k = pair[index // 3]
            v = VIEWS[index % 3]
            require(set(packet) == {"changes", "compact"}, "metadata in stimulus")
            changes = packet["changes"]
            ids = [j for j, _ in changes]
            require(
                ids and ids == sorted(set(ids)) and min(ids) >= 0 and max(ids) < 1280 * 800,
                "invalid addresses",
            )
            require(
                all(
                    len(c) == 3 and any(c) and all(type(x) is int and -255 <= x <= 255 for x in c)
                    for _, c in changes
                ),
                "invalid RGB",
            )
            bounds = [
                min(j % 1280 for j in ids),
                min(j // 1280 for j in ids),
                max(j % 1280 for j in ids),
                max(j // 1280 for j in ids),
            ]
            require(tuple(bounds) == tuple(session["bounds"][index]), "frame bounds")
            base = packets[index - index % 3]["changes"]
            if v == "move":
                require(changes == [[j - 63 - 32 * 1280, c] for j, c in base], "translation not exact")
            if v == "zoom":
                require(changes != base, "ineffective zoom")
            key = digest(changes)
            rows.append(
                {
                    "family": family,
                    "index": index,
                    "key": k,
                    "view": v,
                    "pixels": len(changes),
                    "channels": sum(x != 0 for _, c in changes for x in c),
                    "x0": bounds[0],
                    "y0": bounds[1],
                    "x1": bounds[2],
                    "y1": bounds[3],
                    "changes_sha": key,
                    "blank": frames[v, k][0],
                    "shown": frames[v, k][1],
                    "lr0074_key": int(k in previous_signs),
                    "lr0074_delta": int(key in previous_delta),
                    "lr0073_delta": int(key in earlier),
                    "lr0071_pair": int(history["pairs"][v + k] == frames[v, k]) if history else None,
                }
            )
    require(len({r["changes_sha"] for r in rows}) == 36, "duplicate stimulus")
    return rows


def extract(root, destination, history=HISTORY):
    destination.mkdir(exist_ok=True, parents=True)
    bank, evidence = {}, {}
    for family, pair in PAIRS.items():
        bank[str(family)], evidence[str(family)] = audit(root, family, pair)
    old = None
    if history.is_file():
        old = {
            "source_sha": journal.fingerprint(history),
            "pairs": {
                r["view"] + r["letter"]: r["frames"]
                for r in records(history)
                if r["view"] in VIEWS and r["letter"] in "".join(PAIRS.values())
            },
        }
    rows = compare(bank, evidence, old)
    save(destination / "bank.json.gz", bank)
    save(destination / "evidence.json.gz", evidence)
    save(destination / "history.json.gz", old)
    csv_write(destination / "audit.csv", rows)
    manifest = {
        "sha256": journal.fingerprint(destination / "bank.json.gz"),
        "payload": digest(bank),
        "evidence": digest(evidence),
        "history": digest(old),
        "width": 1280,
        "height": 800,
        "families": list(PAIRS),
        "order": list(VIEWS),
        "encoder": journal.fingerprint(BINARY),
        "input_files": {
            str(p.relative_to(LAB)): journal.fingerprint(p)
            for p in (
                ARCHIVE / "bank.json.gz",
                ARCHIVE / "evidence.json.gz",
                LAB / "sensory_field/results/still.json.gz",
                LAB / "examples/sensory_field.rs",
                LAB / "observatory/guest.sh",
                Path(__file__),
            )
        },
    }
    save(destination / "manifest.json", manifest)
    print("bank sha256", manifest["sha256"], "payload", manifest["payload"])
    for k in ("lr0071_pair", "lr0073_delta", "lr0074_delta", "lr0074_key"):
        print(k, sum(r[k] or 0 for r in rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path)
    p.add_argument("destination", type=Path)
    a = p.parse_args()
    extract(a.raw, a.destination)
