"""Recheck the chosen bridge strength on disjoint network and scene combinations."""

import argparse
import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write

from .analysis import classify, readout
from .bridge import execute_one, original, validate
from .study import CAPTURES, FAMILIES, HERE, SEEDS

RESERVED = {"raster": FAMILIES[3:], "desktop": CAPTURES[2:]}
NETWORKS = SEEDS[3:]
FACTOR = 1.5


def pairs():
    return [
        (kind, f, s)
        for kind, familia in RESERVED.items()
        for f, s in itertools.product(familia, NETWORKS)
    ]


def collect(raw, folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda p: execute_one(raw, folder, p), pairs()))
    outcomes = []
    for kind, family, seed in pairs():
        key = kind, family, seed
        old = original(raw, key)
        job = runner.load(folder / (f"{kind}-{family}-{seed}.json.gz"))
        check(tuple(job["pair"]) == key, "invalid job")
        checked = validate(job, old)
        for layout, weak in itertools.product(("direct", "relay"), (False, True)):
            arm = checked[FACTOR, layout, weak]
            n = len(arm["trials"]) // 2
            measurements = list(
                readout(arm["trials"][n:], arm["trials"][:n], arm["blank"], 2)
            )
            outcomes.append(
                {
                    "kind": kind,
                    "family": family,
                    "seed": seed,
                    "layout": layout,
                    "weak": weak,
                    "scores": [x["scores"] for x in measurements],
                    "spikes": [x["spikes"] for x in measurements],
                    "tail": [x[1] for x in arm["persistence"][n:]],
                    "source": old["digest"],
                    "replay": job["sha"],
                    "blank": len(arm["blank"]["spikes"][2]),
                    "blank_tail": arm["blank_persist"][1],
                }
            )
    return outcomes


def summarize(rows):
    order = [
        (k, f, s, l, w)
        for k, f, s in pairs()
        for l, w in itertools.product(("direct", "relay"), (False, True))
    ]
    check(
        [(r["kind"], r["family"], r["seed"], r["layout"], r["weak"]) for r in rows]
        == order,
        "holdout pairing",
    )
    groups = []
    for kind, weak in itertools.product(RESERVED, (False, True)):
        by_layout = []
        for layout in ("direct", "relay"):
            runs = [
                r
                for r in rows
                if (r["kind"], r["weak"], r["layout"]) == (kind, weak, layout)
            ]
            counts = [
                [classify(sc, i) for i, sc in enumerate(r["scores"])] for r in runs
            ]
            n = sum(len(v) for v in counts)
            hits = sum(c[0] for v in counts for c in v)
            by_layout.append(
                (
                    hits / n,
                    crossed(
                        [
                            {**r, "rate": sum(t[0] for t in h) / len(h)}
                            for r, h in zip(runs, counts, strict=True)
                        ],
                        lambda r: r["rate"],
                    ),
                    sum(sum(r["spikes"]) for r in runs) / n,
                )
            )
            groups.append(
                {
                    "kind": kind,
                    "weak": weak,
                    "layout": layout,
                    "trials": n,
                    "correct": hits,
                    "separated": sum(c[1] for v in counts for c in v),
                    "silent": sum(x == 0 for r in runs for x in r["spikes"]),
                    "mean_output_spikes": by_layout[-1][2],
                    "probes_with_late_spikes": sum(
                        x > 0 for r in runs for x in r["tail"]
                    ),
                    "blank_trials_with_late_spikes": sum(
                        r["blank_tail"] > 0 for r in runs
                    ),
                }
            )
        d, h = by_layout
        ci = interval(h[1] - d[1])
        for r in groups[-2:]:
            r["relay_effect"] = ci["mean"]
            r["effect_lower"] = ci["low"]
            r["effect_upper"] = ci["high"]
            r["relay_fraction_of_spikes"] = h[2] / d[2] if d[2] else None
            r["passed"] = ci["mean"] >= -0.05 and (
                not weak or (d[2] > 0 and h[2] / d[2] <= 0.5)
            )
    return groups


def check_mirror(folder):
    profiles = 0
    for kind, family, seed in pairs():
        record = runner.load(folder / f"{kind}-{family}-{seed}.json.gz")
        check(record["sha"] == runner.digest(record["arms"]), "bridge checksum")
        for weak in (False, True):
            d, r = (
                next(
                    a
                    for a in record["arms"]
                    if round(a["gain"], 2) == FACTOR
                    and a["weak"] == weak
                    and a["layout"] == route
                )
                for route in ("direct", "relay")
            )
            for left, right in zip(
                [d["blank"], *d["trials"]], [r["blank"], *r["trials"]], strict=True
            ):
                x, y = left["spikes"], right["spikes"]
                check(
                    x == [y[0], y[2], y[1], y[3]], "mirror asymmetry in heldout trial"
                )
                profiles += 1
    print(
        profiles,
        "heldout profiles have identical whole-tissue activity under bank exchange",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--check-raw", type=Path)
    args = parser.parse_args()
    file = HERE / "results/bridge_holdout.json.gz"
    csv = HERE / "results/bridge_holdout.csv"
    if args.private:
        check(
            args.raw is not None and not file.exists() and not csv.exists(),
            "new examination needs source and output",
        )
        rows = collect(args.raw, args.private)
        group = summarize(rows)
        runner.save(file, rows)
        write(csv, group)
    if args.check_raw:
        check_mirror(args.check_raw)
    groups = summarize(runner.load(file))
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / csv.name
        write(target, groups)
        check(target.read_bytes() == csv.read_bytes(), "holdout table")
    print(
        "Bridge holdout",
        [(r["kind"], r["weak"], r["passed"]) for r in groups if r["layout"] == "relay"],
    )


if __name__ == "__main__":
    main()
