"""Meter the existing two directions once. The additional context reader faces forward."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

import numpy as np
from allocation.freeze import verify
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from role_feedback.corpus import fingerprint, sample
from role_feedback.fit import summary
from role_memory.signals import extract
from segment_memory import index
from segment_memory.fit import flipped
from segment_memory.decode import combine_readers
from .features import active, encode, shuffled, transitions


def previous(binary, folder, lines, corpus):
    rows, steps, config = index.outer(binary, folder, lines, corpus)
    ids = [v[0] for v in rows]
    check(config["outer"]["direction"] == "reverse", "expected two directions")
    path = (folder / "contacts.sqlite").resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(path, uri=True)) as db:
        a, e = index.marks(binary, db, config, "", lines, ids)
        b, g = index.marks(binary, db, config, "second_", [flipped(q) for q in lines], ids)
    return rows, steps, config, dict(a=a, e=e, b=b, g=g)


def baseline(binary, data, base, out, part):
    corpus = "mtop" if data.is_file() else "massive"
    lines, truth, _ = sample(data, part)
    check(truth is None, "targets")
    rows, _, config, meter = previous(binary, base / "model", lines, corpus)
    ids = [v[0] for v in rows]
    reproduced = combine_readers(
        lines,
        ids,
        config["roles"],
        (meter["a"], meter["e"]),
        (meter["b"], meter["g"]),
        "reverse",
        config["outer"]["quarter"] / 4,
    )
    check(rows == reproduced, "changed path")
    if part == "test":
        fixed = read(base / "blind/answers.json.gz")
        check(
            fixed["inputs"] == fingerprint(lines) and rows == fixed["rows"]["chosen"],
            "baseline drift",
        )
    np.savez(out / "original.npz", **meter)
    save(out / "original.json.gz", dict(inputs=fingerprint(lines), rows=rows, config=config))
    print(part, len(rows), config["outer"], flush=True)


def prompts(lines, ids, bank, mode, m):
    groups = shuffled(bank, mode)
    return [
        word
        for q, c in zip(lines, ids, strict=True)
        for word in active(q, c, bank["counts"], groups)
    ] + transitions(m)


def signals(binary, network, queries):
    qs = encode(queries, network["vocab"])
    state = network["state"]
    m = state["outputs"]
    req = dict(op="probe", state=state, probes=qs)
    (out,) = call(binary, "allocate", [req])
    verify(state, qs, out)
    values = np.asarray(out["currents"], dtype=np.float64)
    check(
        len(values) > m + 1 and values.shape == (len(qs), m) and np.isfinite(values).all(),
        "signals",
    )
    return values[: -m - 1], values[-m - 1 :]


def observe(binary, trained, files, config, lines, ids, bank, mode):
    net = read(trained / (mode + ".json.gz"))
    check(
        files["source"] == signature(bank)
        and summary(net) == files["files"][mode]
        and net["intents"] == config["intents"]
        and net["names"] == config["roles"]
        and net["mode"] == mode,
        "incompatible reader",
    )
    return signals(binary, net, prompts(lines, ids, bank, mode, 1 + 2 * len(config["roles"])))


def combine(lines, ids, config, old, new, quarter, offset):
    check(quarter in range(5) and offset in (-2, -1, 0, 1), "bad settings")
    x, t = new
    x = x.copy()
    x[:, 0] += offset / 8
    roles = config["roles"]
    if quarter == 4:
        return extract(lines, ids, roles, x, t)
    ratio = quarter / 4
    reverse = (1 - ratio) * (config["outer"]["quarter"] / 4)
    forward = (1 - ratio) * (1 - config["outer"]["quarter"] / 4)
    # Normalize the forward terms before passing them to the two-sided search.
    left = (
        (old["a"] * forward + x * ratio) / (1 - reverse),
        (old["e"] * forward + t * ratio) / (1 - reverse),
    )
    return combine_readers(lines, ids, roles, left, (old["b"], old["g"]), "reverse", reverse)


def restore(data, observed, part, grade=False):
    lines, truth, _ = sample(data, part, grade)
    doc = read(observed / "original.json.gz")
    check(doc["inputs"] == fingerprint(lines), "changed input")
    rows = doc["rows"]
    with np.load(observed / "original.npz", allow_pickle=False) as archive:
        old = dict(archive)
    return lines, truth, rows, doc["config"], old


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "data", "base", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("part", choices=("eval", "test"))
    baseline(**vars(p.parse_args()))
