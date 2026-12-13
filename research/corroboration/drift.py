"""Prediction precedes confirmation. Paired sensor reversals and stable controls."""

from pathlib import Path
import argparse
import random
import numpy as np
from capability_lab.experiment import check, read, save
from capability_lab.choice import call
from .active import interval
from .evaluate import write

SEEDS = range(12501, 12533)
MODES = ("ordinary", "counts", "reset", "halve")
CONDITIONS = ("changed", "stable", "sparse", "sparse_stable")
PERIODS = {
    "prior": (96, 128),
    "early": (128, 160),
    "late": (160, 256),
    "back": (256, 288),
    "last": (288, 384),
}


def world(seed, cond):
    check(cond in CONDITIONS, "unknown schedule")
    r = random.Random("12500-" + str(seed))
    rates = [0.95, 0.9, 0.8, 0.65]
    r.shuffle(rates)
    chosen = [i for i, p in enumerate(rates) if p >= 0.9]
    labels = []
    events = []
    for i in range(384):
        y = r.randrange(2)
        bits = [y ^ int(r.random() >= p) for p in rates]
        if "stable" not in cond and 128 <= i < 256:
            for j in chosen:
                bits[j] ^= 1
        events.append([bits, y if "sparse" not in cond or i % 4 == 3 else None])
        labels.append(y)
    return events, labels, chosen


def simulate(binary, seed):
    requests = [
        dict(op="stream", memory=mode, events=world(seed, c)[0])
        for c in CONDITIONS
        for mode in MODES
    ]
    records = call(binary, "corroboration", requests)
    return {
        f"{c}-{m}": r
        for r, (c, m) in zip(records, [(c, m) for c in CONDITIONS for m in MODES], strict=True)
    }


def audit(record, mode, events):
    # All local steps reconstructed independently from the confirmed sensory bits.
    w = np.array(record["weights"], dtype=np.float32).reshape(-1, 8, 2)
    v = np.array(record["volts"], dtype=np.float32)
    check(
        w.shape == (384, 8, 2)
        and v.shape == (384, 5, 2)
        and np.isfinite(v).all()
        and np.all((w >= 0) & (w <= 1)),
        "trace dimensions",
    )
    before = np.concatenate([np.full_like(w[:1], 0.5), w[:-1]])
    active = np.array([bits for bits, _ in events]) + np.arange(4) * 2
    expected = before[np.arange(len(events))[:, None], active]
    check(
        np.array_equal(v[:, :4], expected)
        and np.max(np.abs(v[:, 4] - expected.astype(float).sum(1))) < 1e-6,
        "decision depends on a later update",
    )
    touched = np.zeros((len(events), 8), bool)
    touched[np.arange(len(events))[:, None], active] = True
    touched[[t for t, (_, y) in enumerate(events) if y is None]] = False
    check(np.array_equal(before[~touched], w[~touched]), "inactive contact changed")
    if mode == "ordinary":
        return v
    counts = [[0, 0] for _ in range(8)]
    runs = [[] for _ in range(8)]
    resets = 0
    shadow = []
    for t, (_, y) in enumerate(events):
        if y is not None:
            for j in active[t]:
                a = counts[j]
                runs[j] = (runs[j] + [y])[-3:]
                if mode == "reset" and runs[j] == [y] * 3 and a[y] < a[1 - y]:
                    a[:] = [0, 0]
                    a[y] = 2
                    resets += 2
                if mode == "halve" and sum(a) >= 16:
                    a[:] = [x // 2 for x in a]
                a[y] += 1
        shadow.append([[*a] for a in counts])
    h = np.array(shadow, dtype=int) + 1
    check(
        record["switches"] == resets
        and np.array_equal(w, (h / h.sum(2, keepdims=True)).astype(np.float32)),
        "unexpected local update",
    )
    return v


def evaluate(seed, saved):
    out = {}
    for c in CONDITIONS:
        events, labels, changed = world(seed, c)
        stable = [j for j in range(4) if j not in changed]
        for m in MODES:
            rec = saved[f"{c}-{m}"]
            v = audit(rec, m, events)
            yes = v[:, :, 1] > v[:, :, 0]
            h = np.where(
                v[:, :, 0] == v[:, :, 1], 0.5, (yes == np.array(labels)[:, None]).astype(float)
            )
            rows = {}
            for name, (lo, hi) in PERIODS.items():
                values = h[lo:hi]
                rows[name] = dict(
                    focus=float(values[:, changed].mean()),
                    other=float(values[:, stable].mean()),
                    joint=float(values[:, 4].mean()),
                )
            out[f"{c}-{m}"] = dict(periods=rows, switches=rec["switches"])
    for m in MODES:
        for x, y in [("changed", "stable"), ("sparse", "sparse_stable")]:
            check(
                saved[f"{x}-{m}"]["weights"][:128] == saved[f"{y}-{m}"]["weights"][:128],
                "initial states differ",
            )
    return out


def summarize(rows):
    indices = np.random.default_rng(12540).integers(0, len(rows), (4000, len(rows)))
    table = {}
    contrasts = {}
    for c in CONDITIONS:
        for k in ("focus", "other", "joint"):
            for name in PERIODS:
                values = {m: [r[f"{c}-{m}"]["periods"][name][k] for r in rows] for m in MODES}
                tag = f"{c}/{name}/{k}"
                table[tag] = {m: float(np.mean(x)) for m, x in values.items()}
                contrasts[tag] = {
                    m: interval(values["reset"], values[m], indices) for m in MODES if m != "reset"
                }
    return dict(
        n=len(rows),
        values=table,
        contrasts=contrasts,
        switches={c: sum(row[c + "-reset"]["switches"] for row in rows) for c in CONDITIONS},
    )


def run(binary, out):
    d = out / "streams"
    d.mkdir()
    stats = []
    for seed in SEEDS:
        path = d / f"{seed}.json.gz"
        save(path, simulate(binary, seed))
        stats.append(evaluate(seed, read(path)))
        print(seed, flush=True)
    s = summarize(stats)
    write(out / "worlds.json", stats)
    write(out / "drift.json", s)
    print(s["values"]["changed/early/focus"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
