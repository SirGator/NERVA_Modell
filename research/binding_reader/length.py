"""Remove only the within-length variation of the temporal interaction, per window."""

import argparse
from functools import lru_cache
from pathlib import Path
import numpy as np
from visual_reader.score import Bootstrap
from . import audit, data, infer, score
from .data import check, read, write


@lru_cache(maxsize=1)
def distances():
    pos = np.arange(513)
    return (pos[None, :] - pos[:, None]).clip(min=0)


def length_means(bonus):
    n = len(bonus)
    mask = audit.matrices()[0][:n, :n]
    d = distances()[:n, :n][mask]
    return np.bincount(d, weights=bonus[mask], minlength=n) / np.arange(n, 0, -1)


def choose(x, entry):
    n = len(x) - 1
    mask, decay = audit.matrices()
    raw = x[1:].astype(np.float64)
    base = raw[:, 0, None] + raw[None, :, 1]
    base[~mask[:n, :n]] = -np.inf
    extra = np.zeros_like(base)
    for h in range(4):
        a = raw[:, 2 + h * 4 : 6 + h * 4]
        b = raw[:, 18 + h * 4 : 22 + h * 4]
        extra += (a @ b.T) * decay[h, :n, :n] / 4
    actual = divmod(int((base + extra).argmax()), n)
    check(actual == (entry["left"], entry["right"]), "native winner changed before pooling")
    averages = length_means(extra)
    pooled = base + averages[distances()[:n, :n]]
    a, b = divmod(int(pooled.argmax()), n)
    # Keep the original NERVA null in the same units even across windows.
    return float(pooled[a, b]) - entry["null"] / infer.SCALE, a, b


def matched(rows, tk, folder, kind, mode):
    raw = read(folder / "answers.json")
    check(
        raw["kind"] == kind and raw["paired"] and raw.get("training", "paired") == mode, "condition"
    )
    for row, item in zip(rows, raw["items"], strict=True):
        score.check_prompt(row, item)
    windows = [tk.windows(row.prompt) for row in rows]
    top = [None] * len(rows)
    with (folder / "currents.bin").open("rb") as f:
        for i, k in infer.order(windows):
            w = windows[i][k]
            frame = infer.next_frame(f, True, w.size)
            x = np.frombuffer(frame, dtype="<f4", offset=infer.HEADER.size).reshape(w.size + 1, 34)
            margin, a, b = choose(x, raw["items"][i]["records"][k]["paired"])
            rank = (-margin, k, a, b)
            if top[i] is None or rank < top[i]:
                top[i] = rank
        check(not f.read(1), "unused frames")
    pooled = []
    for row, ws, (_, k, a, b) in zip(rows, windows, top, strict=True):
        offsets = ws[k].offsets
        pooled.append(row.prompt.context[offsets[a][0] : offsets[b][1]])
    predictions = {
        m: [
            score.quote(r.prompt.context, x["answers"][m])
            for r, x in zip(rows, raw["items"], strict=True)
        ]
        for m in ("paired", "held", "additive")
    }
    return dict(**predictions, pooled=pooled)


def run(model, folder, config, reference, mode, out):
    inputs = {k: Path(v) for k, v in read(config).items()}
    baseline = read(reference)
    tk = data.Tokenizer(model)
    summary = {}
    for kind in ("xquad", "mlqa", "test"):
        source = inputs["german"] if kind == "test" else inputs[kind]
        rows = data.examples(source, kind, True)
        values = matched(rows, tk, folder / kind, kind, mode)
        result, cases = score.collect(rows, values)
        for key, original in zip(
            ("paired", "held", "additive"),
            ("paired", "held", "disconnected")
            if mode == "paired"
            else ("constant_decay", "constant", "constant_off"),
            strict=True,
        ):
            check(
                result["results"][key]["f1"] == baseline[kind]["results"][original]["f1"],
                "different reference",
            )
        boot = Bootstrap([r.group for r in rows], 11311)
        result["pooled_minus"] = {
            k: boot.paired([x["f1"] for x in cases["pooled"]], [x["f1"] for x in cases[k]])
            for k in ("additive", "held")
        }
        summary[kind] = result
        print(kind, result["results"]["pooled"], flush=True)
        write(out / (kind + ".json"), cases)
    write(out / "report.json", summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "folder", "config", "reference"):
        p.add_argument(name, type=Path)
    p.add_argument("mode", choices=("paired", "held"))
    p.add_argument("out", type=Path)
    run(**vars(p.parse_args()))
