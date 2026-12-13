"""Replay stored currents, independently enumerate all windows, then check the quotes."""

import argparse
from collections import Counter
import ctypes
from functools import lru_cache
from pathlib import Path
import numpy as np
from . import data, infer
from .network import TIMES

Q = 1 << 20
S = infer.SCALE


@lru_cache(maxsize=1)
def kernel():
    # Match the CPU's single-precision decay operation. The continuous replay
    # below uses double precision and a separate, analytic calculation.
    expf = ctypes.CDLL("libm.so.6").expf
    expf.argtypes = [ctypes.c_float]
    expf.restype = ctypes.c_float
    return np.array([[expf(-i / t) for t in TIMES] for i in range(513)], np.float32)


@lru_cache(maxsize=1)
def matrices():
    p = np.arange(513)
    distance = (p[None, :] - p[:, None]).clip(min=0)
    return np.triu(np.ones((513, 513), bool)), np.exp(
        -distance[None] / np.array(TIMES)[:, None, None]
    )


def exact(x, i, j, mode):
    a = x[i]
    b = x[j]
    base = np.rint(a[:, 0].astype(np.float64) * S).astype(np.int64)
    base += np.rint(b[:, 1].astype(np.float64) * S).astype(np.int64)
    if mode == "additive":
        return base
    traces = a[:, 2:18]
    if mode == "paired":
        traces = traces * kernel()[j - i].repeat(4, axis=1)
    q = np.rint(traces * Q).astype(np.int64)
    w = np.rint(b[:, 18:] * Q).astype(np.int64)
    return base + (q * w).sum(1)


def inspect(x, mode, entry):
    """No truncation of the floating point comparison, even for very weak spans."""
    n = len(x) - 1
    mask, decay = matrices()
    raw = x[1:].astype(np.float64)
    base = raw[:, 0, None] + raw[None, :, 1]
    if mode == "paired":
        for h in range(4):
            a = raw[:, 2 + h * 4 : 6 + h * 4]
            b = raw[:, 18 + h * 4 : 22 + h * 4]
            base += (a @ b.T) * decay[h, :n, :n] / 4
    elif mode == "held":
        base += raw[:, 2:18] @ raw[:, 18:].T / 4
    base[~mask[:n, :n]] = -np.inf
    first = base.argmax()
    p = divmod(int(first), n)
    best = float(base[p])
    base[p] = -np.inf
    second = float(base.max())
    base[p] = best
    # Recompute the integer scores of all candidates close to either of the
    # two highest analytic values. This band is checked empirically. The
    # unconstrained analytic maximum and the native result are compared below.
    i, j = np.nonzero(base >= second - 0.0001)
    values = exact(x, i + 1, j + 1, mode)
    a = int(values.argmax())
    q = int(values[a])
    gap = None if len(values) == 1 else q - int(np.partition(values, -2)[-2])
    null = int(exact(x, np.array([0]), np.array([0]), mode)[0])
    data.check(
        (i[a], j[a], q, null, gap)
        == tuple(entry[k] for k in ("left", "right", "value", "null", "gap")),
        "integer decision mismatch",
    )
    actual = (entry["left"], entry["right"])
    lost = best - float(base[actual])
    data.check(lost <= 0.00002 and abs(q / S - base[actual]) <= 0.00001, "electrical error")
    return int(p != actual), lost


def audit(model, binary, path, kind, folder, out, documents=None, selection=None):
    record = data.read(folder / "answers.json")
    data.check(record["kind"] == kind, "different source")
    if kind == "search":
        from . import source

        rows = source.chosen(path, documents, selection)
        prior = data.read(folder.parent / "image/answers.json")
        idx = source.changed(rows, prior["items"])
        data.check(
            idx == record["changed"] and prior["paired"] == record["paired"], "reuse metadata"
        )
        reused = set(range(len(rows))) - set(idx)
        data.check(
            all(record["items"][i] == prior["items"][i] for i in reused), "different reused answers"
        )
        rows = [rows[i] for i in idx]
        record["items"] = [record["items"][i] for i in idx]
    else:
        rows = data.examples(path, kind, documents=documents)
    paired = record["paired"]
    tk = data.Tokenizer(model)
    windows = [tk.windows(r.prompt) for r in rows]
    required = infer.order(windows)
    counts = Counter()
    maximum = 0.0
    with (folder / "currents.bin").open("rb") as file:

        def replay():
            nonlocal maximum
            for index, (i, k) in enumerate(required, 1):
                n = windows[i][k].size
                frame = infer.next_frame(file, paired, n)
                info = record["items"][i]["records"][k]
                x = np.frombuffer(frame, dtype="<f4", offset=infer.HEADER.size).reshape(n + 1, 34)
                counts.update(
                    windows=1, positions=n, spans=n * (n + 1) // 2, inspected=info["inspected"]
                )
                for mode in ("paired", "held", "additive") if paired else ("additive",):
                    changed, loss = inspect(x, mode, info[mode])
                    counts[mode + "_changed"] += changed
                    maximum = max(maximum, loss)
                if index % 400 == 0:
                    print("audit", index, len(required), flush=True)
                yield i, k, frame

        actual = infer.run(rows, windows, paired, binary, replay())
        data.check(
            file.read(1) == b"" and actual == record["items"], "changed response or raw data"
        )
    report = dict(**counts, n=len(rows), max_loss=maximum)
    data.write(out, report)
    print(report, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "binary", "path"):
        p.add_argument(name, type=Path)
    p.add_argument("kind")
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--documents", type=Path)
    p.add_argument("--selection", type=Path)
    audit(**vars(p.parse_args()))
