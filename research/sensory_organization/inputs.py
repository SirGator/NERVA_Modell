"""Audit what the existing Debian visual electrodes actually distinguish."""

import argparse
import gzip
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from sensory_field.capture import KEYS, TEST, TRAIN, VIEWS
from sensory_field.inputs import read

BASE = Path(__file__).resolve().parent
SOURCES = BASE.parent / "sensory_field" / "results"
HASHES = {
    "still": "0083cc086737445b0a713e45b28ac10e0521f43b0e5c5c59105bbeb7bf83fe9b",
    "stimuli": "93f9ee386109a9e5901b087fc20ea7653e253a6b7260956bec1f58bb5cdb760f",
}
SYMBOLS = KEYS[:4]


def receptors(burst):
    """Independent check of generalization/electrodes.rs, including ties on address."""
    votes = Counter()
    for channel, count in burst.items():
        address = int(channel)
        if not (0 <= address < 2**32 and 0 < count <= 65535):
            raise ValueError("invalid input channel or count")
        votes[((address * 0x9E3779B9) & 0xFFFFFFFF) >> 25] += min(count, 4)
    return [64 + i for i in sorted(votes, key=lambda a: (-votes[a], a))[:24]]


def load(source):
    path = SOURCES / f"{source}.json.gz"
    packed = path.read_bytes()
    if sha256(packed).hexdigest() != HASHES[source]:
        raise ValueError("unrecognized recording")
    size, seen = read(path)
    items = json.loads(gzip.decompress(packed))["inputs"]
    if len(items) != len(seen) or size != {"height": 800, "width": 1280}:
        raise ValueError("repeated image or changed dimensions")
    result = {}
    for item in items:
        view, key = item["view"], item["key"]
        frame = seen[view, key]
        active = receptors(item["burst"])
        if (
            active != frame["compact"]
            or len(active) != (0 if key == "-" else 24)
            or len({i for i, _ in frame["changes"]}) != len(frame["changes"])
            or any(not 0 <= i < 1280 * 800 for i, _ in frame["changes"])
        ):
            raise ValueError("inconsistent native electrodes or image coordinates")
        # A simultaneous pulse train is invariant to the original ranking of equal-time events.
        result[view, key] = tuple(sorted(i - 64 for i in active))
    return result


def compare(train, current, symbols=SYMBOLS):
    """A direct sensor reference, never supplied to a model."""
    codebook = {k: [set(train[v, k]) for v in TRAIN] for k in symbols}
    rows = []
    for view in TEST:
        for key in symbols:
            current_set = set(current[view, key])
            scores = {
                k: max(len(current_set & other) for other in book) for k, book in codebook.items()
            }
            winners = [k for k in symbols if scores[k] == max(scores.values())]
            rows.append(
                {
                    "view": view,
                    "key": key,
                    "hits": scores,
                    "repeated": any(current_set in book for book in codebook.values()),
                    "tie": len(winners) > 1,
                    "correct": winners == [key],
                }
            )
    return rows


def inventory():
    data = {s: load(s) for s in HASHES}
    out = {}
    for source, bank in data.items():
        blank = sum(not bank[v, "-"] for v in VIEWS)
        overlap = {
            v: {
                "im": len(set(bank[v, "i"]) & set(bank[v, "m"])),
                "cx": len(set(bank[v, "c"]) & set(bank[v, "x"])),
            }
            for v in VIEWS
        }
        out[source] = {
            "sha256": HASHES[source],
            "silent": blank,
            "overlap": overlap,
            "different": {v: len({bank[v, k] for k in KEYS}) for v in VIEWS},
            "testing": {s: compare(bank, b) for s, b in data.items()},
        }
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    facts = inventory()
    if args.check:
        if facts != json.loads(args.check.read_text()):
            raise ValueError("different electrode audit")
    else:
        print(json.dumps(facts, ensure_ascii=False, indent=2))
