"""Audit currents and factor contrasts. Rows in resampling are complete random worlds."""

import argparse
from dataclasses import replace
from pathlib import Path
import numpy as np
from .experiment import SEEDS, Setting, check, signature, settings, world, request, read, dump


def score(seed, t, record, *, all_probes=False):
    cfg = request(seed, t, all_probes=all_probes)
    check(
        Setting(**record["setting"]) == t and signature(cfg) == record["request"],
        "different training",
    )
    run = record["run"]
    h = t.cells
    b = t.bins
    layers = h // (b * b)
    check(
        run["plastic"] == 2 * h
        and run["neurons"] == 66 + h
        and run["active"] == layers
        and run["contacts"] == h * (2 + 32 // b),
        "layout",
    )
    xy = np.array(cfg["probes"])
    vals = [xy // 16, xy % 16]
    # Independently reconstruct active addresses from the external stimulus.
    codes = np.stack(
        [
            b * np.array(p[0])[vals[i % 2]]
            + np.array(p[1])[vals[(i + int(t.joint)) % 2]]
            + i * b * b
            for i, p in enumerate(cfg["planes"])
        ],
        1,
    )
    w = world(seed)
    y = np.array(w["labels"])
    seen = 0
    predictions = []
    numbers = dict(error=0.0, audits=0, disagreements=0, ties=0)
    audit = cfg["audit"]
    for ix, (block, state) in enumerate(zip(cfg["blocks"], run["states"], strict=True)):
        seen += len(block)
        check(seen == state["seen"], "spike schedule")
        weights = np.array(state["weights"], dtype=np.float32).reshape(h, 2).astype(float)
        v = np.array(state["volts"])
        check(np.array_equal(v, weights[codes].sum(1)), "wrong active contacts")
        live = np.array(state["native"], dtype=np.float32).astype(float)
        err = float(abs(live - v[audit]).max())
        check(err <= 1e-4 and abs(err - state["error"]) < 1e-12, "audit mismatch")
        guesses = v[:, 1] > v[:, 0]
        inconsistent = int(((live[:, 1] > live[:, 0]) != guesses[audit]).sum())
        check(inconsistent == state["disagreements"], "wrong flip count")
        numbers["disagreements"] += inconsistent
        numbers["audits"] += len(audit)
        numbers["error"] = max(numbers["error"], err)
        numbers["ties"] += int((v[:, 1] == v[:, 0]).sum())
        hits = guesses == y
        if not t.joint:
            squares = hits.reshape(8, 2, 8, 2).sum((1, 3))
            check(int(squares.max()) <= 3 and int(squares.min()) >= 1, "violates additive ceiling")
        if t.blind:
            check(np.all(hits.reshape(-1, 2).sum(1) == 1), "sensor ceiling")
        predictions.append(guesses)
    a, bb, c1, c4, c8 = [r == y for r in predictions]
    old = w["old"]
    fresh = w["new"] if t.broad else w["new"][:32]
    common = w["new"][:32]
    change = w["change"]
    kept = old[32:]
    results = dict(
        a=a[old].mean(),
        retained=bb[old].mean(),
        loss=(a & ~bb)[old].mean(),
        gained=(~a & bb)[old].mean(),
        net=a[old].mean() - bb[old].mean(),
        before=a[fresh].mean(),
        acquisition=bb[fresh].mean(),
        first32=bb[common].mean(),
        conditional=bb[old][a[old]].mean() if a[old].any() else 0,
        joint_score=(bb[old].mean() + bb[fresh].mean()) / 2,
        correct_before=bb[change].mean(),
        retained_before=bb[kept].mean(),
        collisions=1 - len({tuple(x) for x in codes}) / 256,
    )
    for name, p in (("one", c1), ("four", c4), ("eight", c8)):
        results[name] = (~p)[change].mean()
        results["stable_" + name] = p[kept].mean()
        results["b_" + name] = p[fresh].mean()
        results["switch_" + name] = (bb & ~p)[change].mean()
    return results, numbers, np.array(predictions)


def summary(vals):
    return {k: float(np.mean([r[k] for r in vals])) for k in vals[0]}


def interval(delta, draws):
    return dict(
        mean=float(delta.mean()),
        interval=np.quantile(delta[draws].mean(1), [0.025, 0.975]).tolist(),
        positive=int((delta > 0).sum()),
        negative=int((delta < 0).sum()),
    )


def evaluate(folder, out):
    all_specs = list(settings())
    main = Setting()
    by_t = {t: [] for t in all_specs}
    totals = dict(error=0.0, audits=0, disagreements=0, ties=0)
    for seed in SEEDS:
        entries = read(folder / f"{seed}.json.gz")
        for t, record in zip(all_specs, entries, strict=True):
            numbers, stats, _ = score(seed, t, record)
            by_t[t].append(numbers)
            for k, v in stats.items():
                totals[k] = max(totals[k], v) if k == "error" else totals[k] + v
        print("checked", seed, flush=True)
    draws = np.random.default_rng(12131).integers(len(SEEDS), size=(2000, len(SEEDS)))
    comparisons = {}

    def contrast(label, a, b):
        comparisons[label] = {
            k: interval(
                np.array([x[k] - y[k] for x, y in zip(by_t[a], by_t[b], strict=True)]), draws
            )
            for k in by_t[a][0]
        }

    for label, variant in (
        ("joint", replace(main, joint=False)),
        ("scale", replace(main, cells=32)),
        ("density", replace(main, bins=2)),
        ("practice", replace(main, repeats=1)),
        ("diversity", replace(main, broad=False)),
        ("sensor", replace(main, blind=True)),
    ):
        contrast(label, main, variant)
    for b in (2, 4, 8, 16):
        native = replace(main, bins=b)
        contrast("adaptive" + str(b), replace(native, rate="adaptive"), native)
    contrast("selectivity", replace(main, bins=16), main)
    report = dict(
        count=len(SEEDS) * len(all_specs),
        states=len(SEEDS) * len(all_specs) * 5,
        stats=totals,
        primary=comparisons["joint"]["retained"],
        comparisons=comparisons,
        table={t.tag: summary(rows) for t, rows in by_t.items()},
    )
    for filename, obj in [
        ("report.json", report),
        ("worlds.json", {t.tag: v for t, v in by_t.items()}),
    ]:
        with (out / filename).open("xb") as f:
            f.write(dump(obj) + b"\n")
    print("summary", report["primary"], totals)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    evaluate(**vars(p.parse_args()))
