"""Reproduce the two matched-change comparisons in LR-0090-G."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from cortex_timing.analysis import metrics
from ndm0 import host
from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from representation_capacity.analysis import code
from selectivity.tables import write
from temporal_access.study import checksum

from .analysis import unpack_archive
from .study import HERE, LAB, design, material

BASE = HERE / "results/confirm/observations.json.gz"
DEST = HERE / "results/controls"
BIN = LAB / "target/release/examples/conduction_controls"
MODES = ("learned", "subsite_swapped", "sparse_reassigned")


def measure(record):
    seed, family = record["seed"], record["family"]
    a = next(r for r in record["result"]["arms"] if r["name"] == "aligned")
    image = material(seed, family)
    request = {
        "seed": seed,
        "family": family,
        "aligned": a["shifts"],
        **{k: image[k] for k in ("references", "probes")},
    }
    data, cost = host.execute(request, 150, BIN)
    check(data is not None, f"Native matched intervention failed {seed}/{family}")
    check([x["mode"] for x in data] == list(MODES), "wrong matched arms")
    check(
        all(data[0][k] == a[k] for k in ("references", "probes", "jittered")),
        "reference changed",
    )
    rows = []
    for arm in data:
        refs = [code(s, "temporal") for s in arm["references"]]
        for part in ("probes", "jittered"):
            result = metrics(refs, [code(s, "temporal") for s in arm[part]])
            rows.append(
                {
                    "mode": arm["mode"],
                    "condition": part,
                    "moved": arm["assignments_moved"],
                    "fallback": arm["fallback_targets"],
                    **result,
                }
            )
    return {
        "seed": seed,
        "family": family,
        "input_sha": runner.digest(request),
        "native_sha": runner.digest(data),
        "metrics": rows,
        "cost": cost,
    }


def campaign():
    source = unpack_archive(runner.load(BASE))
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(measure, source["records"]))
    paths = (
        Path(__file__),
        HERE / "CONTROLS.md",
        HERE / "controls.rs",
        HERE / "native.rs",
        LAB / "examples/conduction_controls.rs",
    )
    return {
        "base_sha": checksum(BASE),
        "source": {str(p.relative_to(LAB)): checksum(p) for p in paths},
        "binary": checksum(BIN),
        "records": results,
    }


def summary(data):
    check(data["base_sha"] == checksum(BASE), "source archive changed")
    for p, sha in data["source"].items():
        check(checksum(LAB / p) == sha, f"source changed: {p}")
    check(
        [(r["seed"], r["family"]) for r in data["records"]] == list(design("confirm")),
        "missing paired records",
    )
    groups = defaultdict(list)
    for r in data["records"]:
        for q in r["metrics"]:
            groups[q["mode"], q["condition"]].append(
                {**q, "seed": r["seed"], "family": r["family"]}
            )
    output = []
    for (mode, part), rows in sorted(groups.items()):
        diff = crossed(rows, proportion) - crossed(groups["learned", part], proportion)
        output.append(
            {
                "mode": mode,
                "probe": part,
                "n": sum(q["n"] for q in rows),
                "correct": sum(q["correct"] for q in rows),
                "active": sum(q["active"] for q in rows),
                "clear": sum(q["clear"] for q in rows),
                "median_reassigned": median(q["moved"] for q in rows),
                "fallback_targets": sum(q["fallback"] for q in rows),
                **interval(diff),
            }
        )
    return output


def proportion(row):
    return row["correct"] / row["n"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    m = p.add_mutually_exclusive_group()
    m.add_argument("--collect", action="store_true")
    m.add_argument("--replay", action="store_true")
    args = p.parse_args()
    path = DEST / "observations.json.gz"
    if args.collect:
        data = campaign()
        DEST.mkdir(parents=True, exist_ok=False)
        runner.save(path, data)
        write(DEST / "groups.csv", summary(data))
    archive = runner.load(path)
    with TemporaryDirectory() as tmp:
        csv = Path(tmp) / "groups.csv"
        write(csv, summary(archive))
        check(csv.read_bytes() == (DEST / "groups.csv").read_bytes(), "changed table")
    if args.replay:
        repeat = campaign()
        check(
            [{k: v for k, v in r.items() if k != "cost"} for r in repeat["records"]]
            == [
                {k: v for k, v in r.items() if k != "cost"} for r in archive["records"]
            ],
            "matched native replay changed",
        )
    print("Verified", len(archive["records"]), "matched-delay comparisons")


if __name__ == "__main__":
    main()
