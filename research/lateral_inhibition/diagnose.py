"""Locate losses by bank and distinguish lost trials from gains on other trials."""

import argparse
import itertools
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check
from neural_scaling import runner
from selectivity.tables import write

from .analysis import RESULTS, decision, measurements, validate
from .study import design, params, settings

BANKS = ("input", "relay", "receiver")


def collect(raw, brief):
    stage = "confirm"
    variants = settings(stage, brief["manifest"]["decision"])
    selected = variants[-1]
    control = (0, *selected[1:])
    observed = []
    for assignment, anchor in zip(design(stage), brief["records"], strict=True):
        kind, family, seed = assignment
        arc = runner.load(raw / f"{kind}-{family}-{seed}.json.gz")
        check(
            arc["sha"] == anchor["sha"], "raw response differs from archived campaign"
        )
        data = validate(arc, stage, assignment, variants)
        treatment = {params(v["setting"]): v for v in data["variants"]}
        arms = [treatment[p] for p in (control, selected)]
        for a, b in zip(*(v["conditions"] for v in arms), strict=True):
            if not a["weak"]:
                continue
            for bank, ix in zip(BANKS, range(3), strict=True):
                x, y = (list(measurements(c, ix)) for c in (a, b))
                for u, v in zip(x, y, strict=True):
                    check(u["scene"] == v["scene"], "wrong probe pairing")

                    def properties(r):
                        return [
                            decision(r["scores"], r["scene"])["correct"],
                            r["signal"],
                            r["silence"],
                        ]

                    observed.append(
                        {
                            "kind": kind,
                            "family": family,
                            "seed": seed,
                            "bank": bank,
                            "crowded": a["crowded"],
                            "scene": u["scene"],
                            "control": properties(u),
                            "lateral": properties(v),
                        }
                    )
    return observed


def summarize(rows):
    results = []
    for kind, bank, crowded in itertools.product(
        ("raster", "desktop"), BANKS, (False, True)
    ):
        group = [
            r
            for r in rows
            if (r["kind"], r["bank"], r["crowded"]) == (kind, bank, crowded)
        ]
        check(len(group) == 144, "incomplete paired diagnosis")
        for i, k in enumerate(("correct", "signal", "silence")):
            counts = Counter((r["control"][i], r["lateral"][i]) for r in group)
            results.append(
                {
                    "kind": kind,
                    "bank": bank,
                    "crowded": crowded,
                    "measure": k,
                    "preserved": counts[1, 1],
                    "control_only": counts[1, 0],
                    "lateral_only": counts[0, 1],
                    "neither": counts[0, 0],
                    "control": counts[1, 0] + counts[1, 1],
                    "lateral": counts[0, 1] + counts[1, 1],
                }
            )
    check(len(rows) == 144 * 2 * 3 * 2, "diagnosis has extra records")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    base = RESULTS / "confirm"
    observed = base / "paired_weak.json.gz"
    csv = base / "paired_weak.csv"
    if args.generate:
        check(
            args.private and not observed.exists() and not csv.exists(),
            "new observation needs private raw data",
        )
    if args.private:
        raw = collect(args.private, runner.load(base / "observations.json.gz"))
        if args.generate:
            runner.save(observed, raw)
            write(csv, summarize(raw))
        check(runner.load(observed) == raw, "different paired cases")
    results = summarize(runner.load(observed))
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / csv.name
        write(target, results)
        check(target.read_bytes() == csv.read_bytes(), "different summary")
    print("Validated", len(results), "paired loss and gain comparisons")


if __name__ == "__main__":
    main()
