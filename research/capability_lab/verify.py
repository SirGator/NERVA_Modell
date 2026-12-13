"""Run all probes in the real simulator. Compare with isolated forks and exact sums."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
import numpy as np
from .experiment import (
    Setting,
    SEEDS,
    query,
    request,
    settings,
    read,
    save,
    check,
    world,
    dump,
    signature,
)
from .score import score, interval, summary


def collect(binary, folder, out, workers=3):
    out.mkdir(exist_ok=False)
    check(1 <= workers <= 8, "workers")

    def one(seed):
        rows = [(t, request(seed, t, all_probes=True)) for t in settings()]
        records = list(query(binary, rows))
        original = read(folder / f"{seed}.json.gz")
        for (t, cfg), old, r in zip(rows, original, records, strict=True):
            reduced = request(seed, t)
            check(
                old["request"] == signature(reduced)
                and cfg == dict(reduced, audit=list(range(256))),
                "config",
            )
            for u, v in zip(old["run"]["states"], r["run"]["states"], strict=True):
                check(
                    u["volts"] == v["volts"] and u["weights"] == v["weights"], "different training"
                )
                check([v["native"][i] for i in reduced["audit"]] == u["native"], "different fork")
        save(out / f"{seed}.json.gz", records)
        print("replayed", seed, flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(one, SEEDS))


def live(entry):
    volts = np.array([s["native"] for s in entry["run"]["states"]], dtype=np.float32)
    check(volts.shape == (5, 256, 2), "missing probes")
    return volts[:, :, 1] > volts[:, :, 0]


def verify(folder, out):
    specs = list(settings())
    by_t = {t: [] for t in specs}
    errors = []
    gap = 0.0
    probes = 0
    for seed in SEEDS:
        w = world(seed)
        y = np.array(w["labels"])
        entries = read(folder / f"{seed}.json.gz")
        for t, record in zip(specs, entries, strict=True):
            _, info, ref = score(seed, t, record, all_probes=True)
            gap = max(gap, info["error"])
            probes += info["audits"]
            predictions = live(record)
            for i, j in np.argwhere(predictions != ref):
                s = record["run"]["states"][i]
                errors.append([seed, t.tag, int(i), int(j), s["native"][j], s["volts"][j]])
            old, new, rev = w["old"], w["new"][: 128 if t.broad else 32], w["change"]
            a, b, c1, c4, c8 = predictions == y
            if t.blind:
                check(
                    np.all((predictions == y).reshape(-1, 2).sum(1) == 1),
                    "impossible discrimination",
                )
            by_t[t].append(
                dict(
                    a=a[old].mean(),
                    retained=b[old].mean(),
                    loss=(a & ~b)[old].mean(),
                    net=a[old].mean() - b[old].mean(),
                    acquisition=b[new].mean(),
                    first32=b[new[:32]].mean(),
                    one=(~c1)[rev].mean(),
                    four=(~c4)[rev].mean(),
                    eight=(~c8)[rev].mean(),
                    stable_eight=c8[old[32:]].mean(),
                    b_eight=c8[new].mean(),
                )
            )
        print("audited", seed, flush=True)
    check(probes == len(SEEDS) * len(specs) * 256 * 5, "coverage")
    draws = np.random.default_rng(12131).integers(len(SEEDS), size=(2000, len(SEEDS)))
    comparisons = {}
    main = Setting()
    for label, variant in (
        ("separate", replace(main, joint=False)),
        ("adaptive", replace(main, rate="adaptive")),
        ("size", replace(main, cells=32)),
        ("bins2", replace(main, bins=2)),
        ("practice", replace(main, repeats=1)),
        ("diversity", replace(main, broad=False)),
    ):
        comparisons[label] = {
            k: interval(
                np.array([x[k] - y[k] for x, y in zip(by_t[main], by_t[variant], strict=True)]),
                draws,
            )
            for k in by_t[main][0]
        }
    report = dict(
        count=probes,
        errors=errors,
        max_error=gap,
        primary=comparisons["separate"]["retained"],
        comparisons=comparisons,
        table={t.tag: summary(rows) for t, rows in by_t.items()},
    )
    with out.open("xb") as f:
        f.write(dump(report) + b"\n")
    print("verified", probes, len(errors), gap, report["primary"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=3)
    args = p.parse_args()
    collect(**vars(args))
    verify(args.out, args.out.parent / "live.json")
