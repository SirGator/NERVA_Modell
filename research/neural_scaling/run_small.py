"""E00 and the E01–02 pilot. No outcome-dependent selection here."""

import argparse
from pathlib import Path

from .runner import case, digest, generate, load, stage

PILOT = [(1, 256), (1, 512), (2, 512), (4, 512), (4, 1024), (8, 1024), (8, 2048)]


def initial():
    a = case("checkpoint", 1, 256, False, 58, 14)
    a["checkpoint"] = 26
    return [a, dict(a, id="gain", options={"gain": True})]


def pilot():
    return [
        case(f"p{p}n{n}s{int(s)}", p, n, s, seed, family)
        for p, n in PILOT
        for s in (False, True)
        for seed in range(101, 107)
        for family in (21, 22)
    ]


def sanity(folder):
    for spec in initial():
        run = load(folder / (spec["id"] + ".json.gz"))
        if not run["result"]["snapshot"] or not run["result"]["end"]["learned"]:
            raise ValueError("unexercised checkpoint")
        for graph in (run["result"]["initial"], run["result"]["end"]):
            if graph["degree"] != [16, 16] or graph["s"] != graph["n"] * 16:
                raise ValueError("degree mismatch")
            if (
                abs(sum(graph["mass"]) - graph["n"]) > 1e-6
                or abs(sum(map(sum, graph["flow"])) - graph["s"]) > 1e-5
            ):
                raise ValueError("regional mass mismatch")
    for p in (1, 2, 4, 8):
        for scaled in (False, True):
            x = generate(p, scaled, 11)
            if len({digest(s) for s in x}) != 30 or len(x[0]["changes"]) != 32 * (p * p if scaled else 1):
                raise ValueError("source collision or unintended resampling")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--pilot-only", action="store_true")
    args = parser.parse_args()
    if not (args.folder / "reference").is_dir():
        parser.error("run the pinned LR-0073 reference first")
    from .validate import reference

    reference(args.folder / "reference")
    if not args.pilot_only:
        stage(args.folder / "small", initial(), args.workers)
    sanity(args.folder / "small")
    stage(args.folder / "pilot", pilot(), args.workers)
