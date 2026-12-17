"""Replay full RGB trajectories into the original Baby-1 receptor host."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from baby1_copy.sensory_effect.analysis import representations
from baby1_copy.sensory_effect.capture import BINARY, capture
from ndm_desktop import model
from neural_scaling import runner
from selectivity.tables import write

from . import capture as physical

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
MODES = ("contrast_1", "difference_8")
CODES = ("exact", "binned", "counts", "carriers")


def branches(manifest):
    for run in manifest["runs"]:
        for group in run["groups"]:
            for branch in group["branches"]:
                actions = tuple(step["action"] for step in branch["steps"])
                frames = [group["before"], *(step["after"] for step in branch["steps"])]
                yield (run["scene"], group["split"], group["prefix"], *actions), frames


def trajectory(path, timeline):
    steps = capture(path, timeline, bands=False)
    require(len(steps) == len(timeline) == 3, "unexpected RGB timeline length")
    samples = []
    for item in steps[1:]:
        samples.append(
            {
                kind: {mode: item[kind][mode] for mode in MODES}
                for kind in ("actual", "repeat")
            }
            | {"changes": item["changes"]}
        )
    return samples


def measure(manifest, root):
    model.BIN = BINARY.resolve(strict=True)
    initial_binary = fingerprint(BINARY)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [
            (key, pool.submit(trajectory, root / key[0] / "frames", frames))
            for key, frames in branches(manifest)
        ]
        records = [
            {"branch": list(key), "responses": reply.result()} for key, reply in jobs
        ]
    require(
        fingerprint(BINARY) == initial_binary, "receptor host changed during replay"
    )
    return {
        "binary": initial_binary,
        "inputs": runner.digest(manifest),
        "records": records,
    }


def select_triplet(patterns, previous):
    if previous is None:
        a = patterns[("a", "a")][0]["actual"]
        b = patterns[("b", "b")][0]["actual"]
        require(
            a == patterns[("a", "b")][0]["actual"]
            and b == patterns[("b", "a")][0]["actual"],
            "the same first impulse depends on the later action",
        )
        return a, b, patterns[("wait", "wait")][0]["actual"]
    a, b = patterns[(previous, "a")][1], patterns[(previous, "b")][1]
    require(
        a["repeat"] == b["repeat"],
        "second-step control depends on the following action",
    )
    return a["actual"], b["actual"], a["repeat"]


def describe(manifest, data):
    require(
        data["inputs"] == runner.digest(manifest), "different physical trajectories"
    )
    groups = defaultdict(dict)
    for (key, _), record in zip(branches(manifest), data["records"], strict=True):
        require(record["branch"] == list(key), "unexpected replay order")
        groups[key[:3]][key[3:]] = record["responses"]
        if key[3:] == ("wait", "wait"):
            require(
                all(
                    sample["actual"] == sample["repeat"]
                    and not sample["changes"]["pixels"]
                    for sample in record["responses"]
                ),
                "wait changed the sensory code",
            )
    results = []
    for (scene, split, prefix), patterns in groups.items():
        for previous in (None, "a", "b"):
            triplet = select_triplet(patterns, previous)
            for mode in MODES:
                a, b, rest = (representations(values[mode]) for values in triplet)
                results.append(
                    {
                        "scene": scene,
                        "split": split,
                        "prefix": prefix,
                        "previous": previous or "start",
                        "mode": mode,
                        "dose_a": len(a["counts"]),
                        "dose_b": len(b["counts"]),
                        "dose_wait": len(rest["counts"]),
                        "a_b": int(a["exact"] != b["exact"]),
                        "equal_dose_a_b": int(
                            a["exact"] != b["exact"]
                            and len(a["counts"]) == len(b["counts"])
                        ),
                        **{
                            kind: int(len({a[kind], b[kind], rest[kind]}) == 3)
                            for kind in CODES
                        },
                    }
                )
    return results


def summary(rows):
    aggregate = defaultdict(list)
    for row in rows:
        key = (row["split"], row["mode"], 1 if row["previous"] == "start" else 2)
        aggregate[key].append(row)
    return [
        {
            "split": split,
            "mode": mode,
            "step": depth,
            "comparisons": len(parts),
            **{
                column: sum(p[column] for p in parts)
                for column in ("a_b", "equal_dose_a_b", *CODES)
            },
        }
        for (split, mode, depth), parts in sorted(aggregate.items())
    ]


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("command", choices=("run", "verify", "replay"))
    args.add_argument("--private", type=Path)
    opt = args.parse_args()
    if opt.command == "run":
        require(opt.private is not None, "original RGB archive required")
        RESULTS.mkdir()
        manifest = physical.verify(runner.load(opt.private / "manifest.json"))
        data = measure(manifest, opt.private)
        runner.save(RESULTS / "physical.json", manifest)
        runner.save(RESULTS / "pulses.json.gz", data)
    else:
        manifest = physical.verify(runner.load(RESULTS / "physical.json"))
        data = runner.load(RESULTS / "pulses.json.gz")
        if opt.command == "replay":
            require(opt.private is not None, "original RGB archive required")
            require(
                physical.verify(runner.load(opt.private / "manifest.json")) == manifest,
                "private provenance differs",
            )
            measured = measure(manifest, opt.private)
            require(
                measured["records"] == data["records"],
                "native receptor response differs",
            )
    rows = describe(manifest, data)
    for name, table in (("comparisons.csv", rows), ("summary.csv", summary(rows))):
        dest = RESULTS / name
        if opt.command == "run":
            write(dest, table)
        else:
            with TemporaryDirectory() as work:
                computed = Path(work) / name
                write(computed, table)
                require(
                    computed.read_bytes() == dest.read_bytes(), "saved summary differs"
                )
    print(
        f"{len(data['records'])} native trajectories, {len(rows)} paired sensory comparisons"
    )


if __name__ == "__main__":
    main()
