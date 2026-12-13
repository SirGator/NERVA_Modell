"""Exercise-dependent plasticity with a per-example matched-step control."""

import argparse
from pathlib import Path
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from .corpus import partition, strict, draw
from .storage import pairs, plan, diagnostic, seen_ok


def predict(binary, base, train, dev, test, d, file):
    check(base["configuration"]["epoch"] == 8, "unexpected course length")
    items = train + dev + test
    probes = pairs(items, base)
    n, m = len(train), len(train) + len(dev)
    h = [0] * len(base["vocabulary"])
    for cue, _ in probes[:n]:
        for i in cue:
            h[i] += 8
    check(h[0] == 8 * n and min(h) >= 8, "prior mismatch")
    dy = [d[q.key] for q in dev]
    lesson = list(zip(probes[n:m], dy, strict=True))
    plans = {
        f"{k}-{c}": plan("selective" if k == "frozen" and c else k, c)
        for k in ["frozen", "direct", "mean", "adaptive"]
        for c in [0, 256]
    }
    request = dict(
        op="stream",
        state=base["state"],
        plans=list(plans.values()),
        phases=[dict(lessons=lesson, probes=probes)],
        exposures=h,
    )
    (sims,) = call(binary, "allocate", [request])
    values = dict(zip(plans, sims, strict=True))
    save(
        file,
        dict(request=signature(request), keys=[q.key for q in items], plans=plans, results=values),
    )
    return read(file)


def run(root, blind, first, binary, out):
    base = read(blind / "best.json.gz")
    train, names, y = partition(root, "train", True)
    _, lookup, d = partition(root, "validation", True)
    dev = sorted(strict(root, "validation"), key=lambda q: draw(q.key, 12951))
    test = strict(root)
    check(base["names"] == names == lookup, "class order")
    saved = predict(binary, base, train, dev, test, d, out / "prediction.json.gz")
    items = train + dev + test
    n, m = len(train), len(train) + len(dev)
    dy = [d[q.key] for q in dev]
    old = read(first / "second.json.gz")
    check(saved["keys"][n:] == old["keys"], "mismatched controls")
    frames = {k: v["frames"][0] for k, v in saved["results"].items()}
    for k, j in [("frozen-0", "frozen"), ("direct-0", "direct"), ("frozen-256", "selective-256")]:
        prior = old["results"][j]["frames"][0]
        check(
            frames[k]["probes"][n:] == prior["probes"] and frames[k]["before"] == prior["before"],
            "different control",
        )
    _, labels, t = partition(root, "test", True)
    check(names == labels, "different test labels")
    truth = [y[q.key] for q in train] + dy + [t[q.key] for q in test]
    summary = {}
    ref = frames["frozen-0"]["probes"]
    for k, f in frames.items():
        p = f["probes"]
        summary[k] = {
            name: diagnostic(ref[a:b], p[a:b], truth[a:b])
            for name, a, b in [("old", 0, n), ("new", n, m), ("test", m, len(items))]
        }
        summary[k].update(before=sum(seen_ok(f["before"], dy)), used=f["used"], costs=f["costs"])
        print(k, summary[k]["before"], *[summary[k][z]["correct"] for z in ("old", "new", "test")])
    write(out / "regulation.json", summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "blind", "first", "binary", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
