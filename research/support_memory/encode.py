"""Cache sensory address sets for ablations. The archive has no answer annotations."""

from array import array
import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, save, signature
from corroboration.evaluate import write, read as load
from revision_memory.course import digest
from .cues import MODES, WIDTH, encode, frequency
from .readers import restore


def prepare(old, extra, data, reader, part, out):
    x, t, s = restore(old, extra, data, part, reader)
    df = frequency(old)
    if part == "second":
        save(out / "frequency.json.gz", df)
    indices = {k: array("I") for k in MODES}
    offsets = {k: [0] for k in MODES}
    overlap = []
    for q, r, v in zip(x, t, s, strict=True):
        codes, n = encode(q, r, v, df)
        overlap.append(n)
        for k, bits in codes.items():
            indices[k].extend(bits)
            offsets[k].append(len(indices[k]))
    for k in MODES:
        np.save(
            out / (part + "_" + k + ".npy"),
            np.asarray(indices[k], dtype=np.uint32),
            allow_pickle=False,
        )
    meta = dict(
        ids=digest(x), source=signature([t, s]), df=signature(df), offsets=offsets, overlap=overlap
    )
    write(out / (part + "_cues.json"), meta)
    print(part, len(x), [round(len(v) / len(x), 2) for v in indices.values()], flush=True)


def cues(folder, part, name, meta):
    ix = meta["offsets"][name]
    bits = np.load(folder / (part + "_" + name + ".npy"), allow_pickle=False, mmap_mode="r")
    check(ix[0] == 0 and ix[-1] == len(bits) and bits.max() < WIDTH, "bad address table")
    return [bits[a:b].tolist() for a, b in zip(ix[:-1], ix[1:], strict=True)]


def metadata(folder, part, x, t, s):
    v = load(folder / (part + "_cues.json"))
    check(
        v["ids"] == digest(x) and v["source"] == signature([t, s]) and len(v["overlap"]) == len(x),
        "changed source",
    )
    return v


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("old", "extra", "data", "reader", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("parts", nargs="+")
    a = p.parse_args()
    for part in a.parts:
        prepare(a.old, a.extra, a.data, a.reader, part, a.out)
