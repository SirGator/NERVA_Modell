"""Learn local currents on the fitting partition. Thresholds use development only."""

import argparse
from collections import Counter
from pathlib import Path
import random

from passage_memory import corpus as c, encode
from document_memory import corpus as files
from . import native


def training(events, labels):
    x, y = [], []
    for item, (idx, kind) in zip(events, labels, strict=True):
        if kind in ("same", "self"):
            continue
        for _ in range(2 if kind == "changed" else 1):
            x.append(item["x"])
            y.append(kind == "changed" and item["hybrid"] == idx)
    rng = random.Random(9403)
    orders = [rng.sample(range(len(x)), len(x)) for _ in range(64)]
    return dict(inputs=x, targets=y, orders=orders)


def select(events, labels, mode):
    """Integer-scaled utility. Start with abstention and accept tied scores jointly."""
    rows = []
    sizes = Counter(k for _, k in labels)
    n, m = sizes["changed"], sizes["related"]
    c.check(n > 0 and sizes["unrelated"] == m > 0, "invalid calibration set")
    field = "semantic" if mode == "cos" else "hybrid"
    for item, (idx, kind) in zip(events, labels, strict=True):
        if kind in ("same", "self"):
            continue
        c.check(item["exact"] is None, "exact address in transfer group")
        benefit = 2 * m * int(item[field] == idx) if kind == "changed" else -n
        rows.append((item[mode], benefit))
    rows.sort(reverse=True)
    total = peak = 2 * n * m
    threshold = rows[0][0] + 1
    for i, (current, gain) in enumerate(rows):
        total += gain
        if i + 1 < len(rows) and rows[i + 1][0] == current:
            continue
        if total > peak:
            peak, threshold = total, current
    return dict(cut=threshold, utility=peak / (4 * n * m))


def fit(binary, folder, train, dev, out):
    inputs = files.read(train)["events"]
    labels = files.read(folder / "fit-labels.json")
    updates = training(inputs, labels)
    records = native.request(binary, kind="fit", **updates)
    c.check([v["epoch"] for v in records] == [1, 4, 16, 64], "wrong training snapshots")
    tune = files.read(dev)["events"]
    gold = files.read(folder / "dev-labels.json")
    agreed = {k: select(tune, gold, k) for k in ("cos", "mixed")}
    for r in records:
        values = native.score(binary, [e["x"] for e in tune], r["weights"])
        for event, val in zip(tune, values, strict=True):
            event["learned"] = val
        r.update(select(tune, gold, "learned"))
    agreed["learned"] = max(records, key=lambda r: r["utility"])
    files.write(out / "updates.json", updates)
    files.write(out / "curves.json", records)
    files.write(
        out / "gate.json",
        dict(version=1, rules=agreed, binary=native.digest(binary), encoder=encode.FILES),
    )
    for k, v in agreed.items():
        print(k, {name: v[name] for name in v if name != "weights"}, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "folder", "train", "dev", "out"):
        p.add_argument(name, type=Path)
    fit(**vars(p.parse_args()))
