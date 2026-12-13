"""Identify strict changes of a start preference in the actual winning windows."""

import argparse
from pathlib import Path
import numpy as np
from . import audit, data, infer


def witness(x, entry):
    # Indices start at one after the separate null alternative.
    a = 1 + entry["left"]
    c = 1 + entry["right"]
    b = 1 + int(np.rint(x[1 : c + 1, 0].astype(np.float64) * infer.SCALE).argmax())
    if a == b:
        return None
    ends = np.arange(max(a, b), len(x))
    first = audit.exact(x, np.full_like(ends, a), ends, "paired")
    second = audit.exact(x, np.full_like(ends, b), ends, "paired")
    f = first - second
    i = c - int(ends[0])
    j = int(f.argmin())
    data.check(first[i] == entry["value"] and f[i] >= 0, "winner contradicted")
    reversal = bool(f[i] > 0 and f[j] < 0)
    return dict(
        a=a - 1,
        b=b - 1,
        c=c - 1,
        d=int(ends[j] - 1),
        ac=int(first[i]),
        bc=int(second[i]),
        ad=int(first[j]),
        bd=int(second[j]),
        reversal=reversal,
        lower=float(f[i] - f[j]) / (4 * infer.SCALE),
    )


def run(model, questions, folder, out):
    inputs = data.examples(questions, "xquad")
    saved = data.read(folder / "answers.json")
    data.check(saved["paired"] and saved["kind"] == "xquad", "different measurement")
    tk = data.Tokenizer(model)
    windows = [tk.windows(r.prompt) for r in inputs]
    seen = set()
    pairs = {}
    with (folder / "currents.bin").open("rb") as f:
        for i, k in infer.order(windows):
            raw = infer.next_frame(f, True, windows[i][k].size)
            item = saved["items"][i]
            data.check(inputs[i].key == item["key"], "id mismatch")
            if k != item["answers"]["paired"]["window"]:
                continue
            seen.add(i)
            x = np.frombuffer(raw, dtype="<f4", offset=infer.HEADER.size).reshape(-1, 34)
            info = witness(x, item["records"][k]["paired"])
            if info is not None:
                pairs[item["key"]] = dict(window=k, **info)
        data.check(not f.read(1) and len(seen) == 1190, "incomplete comparison")
    limits = [p["lower"] for p in pairs.values() if p["reversal"]]
    result = dict(
        n=len(seen),
        different=len(pairs),
        strict=len(limits),
        median=float(np.median(limits)) if limits else None,
    )
    data.write(out / "examples.json", pairs)
    data.write(out / "report.json", result)
    print(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "questions", "folder", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
