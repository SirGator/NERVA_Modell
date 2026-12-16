"""Exploratory paired resolution changes on the same captured pixel arrays."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_choice.analysis import check
from neural_scaling import runner
from selectivity.tables import write

from .study import HERE, decision, digest, evaluate, responses

GRIDS = ((16, 16), (32, 20), (64, 40), (160, 100))
MODES = ("absolute", "contrast", "centred")


def measure(captures, private):
    results = []
    for info in captures:
        root = private / str(info["seed"])
        paths = {
            role: [root / f"{s['state']}-{role}.rgb" for s in info["scenes"]]
            for role in ("reference", "probe")
        }
        for role, files in paths.items():
            for scene, file in zip(info["scenes"], files, strict=True):
                check(
                    digest(file.read_bytes()) == scene["images"][role]["sha256"],
                    "changed capture",
                )
        dims = info["dimensions"]
        for grid in GRIDS:
            refs, probes = [
                responses(dims, paths["reference"][0], paths[role], grid)
                for role in ("reference", "probe")
            ]
            rows = evaluate("desktop", info["seed"], 0, "cursor", refs, probes)
            results.extend(
                {**r, "width": grid[0], "height": grid[1]}
                for r in rows
                if r["time"] == 128 and r["arm"] in MODES
            )
    return results


def summarize(rows, original):
    same = [r for r in rows if (r["width"], r["height"]) == GRIDS[0]]
    keys = ("session", "scene", "arm")
    primary = {
        tuple(r[k] for k in keys): r
        for r in original
        if r["kind"] == "desktop"
        and r["condition"] == "cursor"
        and r["time"] == 128
        and r["arm"] in MODES
    }
    for r in same:
        check(
            {k: v for k, v in r.items() if k not in ("width", "height")}
            == primary[tuple(r[k] for k in keys)],
            "baseline grid differs",
        )
    seen = set()
    summaries = []
    for w, h in GRIDS:
        for mode in MODES:
            group = [
                r for r in rows if (r["width"], r["height"], r["arm"]) == (w, h, mode)
            ]
            tested = {(r["session"], r["scene"]) for r in group}
            check(
                len(tested) == len(group) == 24, "missing or repeated resolution cases"
            )
            seen.update((w, h, mode, a, b) for a, b in tested)
            own = [r["scores"][r["scene"]] for r in group]
            other = [
                v
                for r in group
                for i, v in enumerate(r["scores"])
                if i != r["scene"] and v is not None
            ]
            strict, separated, silent = (
                sum(x) for x in zip(*(decision(r) for r in group), strict=True)
            )
            lower = min(own) if all(v is not None for v in own) else None
            upper = max(other, default=-1.0)
            summaries.append(
                {
                    "width": w,
                    "height": h,
                    "mode": mode,
                    "n": len(group),
                    "strict": strict,
                    "separated": separated,
                    "silent": silent,
                    "least_own_cosine": lower,
                    "largest_rival_cosine": upper,
                    "common_threshold_exists": lower is not None and lower > upper,
                }
            )
    check(len(seen) == len(rows), "extra resolution records")
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    root = HERE / "results"
    original = runner.load(root / "observations.json.gz")
    data = root / "resolution.json.gz"
    csv = root / "resolution.csv"
    if args.generate:
        check(
            args.private and not data.exists() and not csv.exists(),
            "need fresh output and captures",
        )
    if args.private:
        recorded = measure(original["captures"], args.private)
        if args.generate:
            runner.save(data, recorded)
            write(csv, summarize(recorded, original["rows"]))
        check(recorded == runner.load(data), "resolution measurements changed")
    summary = summarize(runner.load(data), original["rows"])
    with TemporaryDirectory() as tmp:
        target = Path(tmp) / "resolution.csv"
        write(target, summary)
        check(target.read_bytes() == csv.read_bytes(), "changed table")
    print("Validated", len(summary), "resolution comparisons")


if __name__ == "__main__":
    main()
