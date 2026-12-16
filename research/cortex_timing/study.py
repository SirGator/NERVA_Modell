"""Run LR-0090-F with frozen, audited interventions and paired stimulus starts."""

import argparse
import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ndm0 import host
from ndm_choice.analysis import check
from neural_scaling import runner
from representation_capacity.study import material
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BIN = LAB / "target/release/examples/cortex_timing"
ANCHOR = LAB / "representation_capacity/results/confirm/observations.json.gz"
SEEDS = {
    "anchor": (range(90221, 90225), range(90231, 90235)),
    "screen": (range(90311, 90314), range(90321, 90324)),
    "confirm": (range(90331, 90337), range(90341, 90345)),
}
LIMIT = 170


def design(stage):
    return itertools.product(*SEEDS[stage])


def anchor_records():
    data = runner.load(ANCHOR)
    return {
        (r["seed"], r["family"]): r
        for r in data["records"]
        if r["name"] == "detail_fine"
    }


def request(key, stage, archived):
    seed, family = key
    expected = None
    if stage == "anchor":
        record = archived[key]["result"]
        front = record["frontend"]
        expected = next(
            x for x in record["configurations"] if x["shape"]["name"] == "E"
        )["arms"][0]
        signals = [[x[2] for x in front[part]] for part in ("references", "probes")]
    else:
        image = material("detail_fine", family)
        signals = [image["references"], image["probes"]]
    key = "replay" if stage == "anchor" else "frames"
    return {
        "seed": seed,
        "stimuli": {key: dict(zip(("references", "probes"), signals, strict=True))},
        "train": image["train"] if stage == "confirm" else None,
    }, expected


def measure(key, stage, archived, dest):
    job, expected = request(key, stage, archived)
    obs, cost = host.execute(job, LIMIT, BIN)
    check(obs is not None, f"Native run failed {key}: {cost}")
    if expected is not None:
        check(
            all(
                [x["spikes"] for x in obs["arms"][0][part]] == expected[part]
                for part in ("references", "probes")
            ),
            "instrumentation changed historical cortex spikes",
        )
    seed, family = key
    row = {
        "seed": seed,
        "family": family,
        "inputs": runner.digest(job),
        "sha": runner.digest(obs),
        "result": obs,
        "cost": cost,
        "matched_anchor": expected is not None,
    }
    runner.save(dest / f"{seed}-{family}.json.gz", row)
    print(stage, seed, family, cost["cpu_us"], flush=True)


def provenance(stage, workers):
    meta = host.metadata(workers, LIMIT)
    meta.update(
        stage=stage,
        binary=checksum(BIN),
        build="cargo build --offline --locked --release --example cortex_timing",
    )
    for path in (
        Path(__file__),
        HERE / "PLAN.md",
        HERE / "native.rs",
        LAB / "examples/cortex_timing.rs",
        LAB / "relay_transfer/circuit.rs",
        LAB / "activity_regulation/circuit.rs",
        LAB / "representation_capacity/native.rs",
        LAB / "representation_capacity/study.py",
        LAB / "representation_capacity/stimuli.py",
    ):
        meta["source"][str(path.relative_to(LAB.parents[1]))] = checksum(path)
    if stage == "anchor":
        meta["anchor"] = checksum(ANCHOR)
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=SEEDS)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=8)
    parser.add_argument("--selection", type=Path)
    args = parser.parse_args()
    selection = runner.load(args.selection) if args.selection else None
    check(
        args.stage != "confirm" or (selection and "regime" in selection),
        "missing pilot choice",
    )
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    meta = provenance(args.stage, args.workers)
    meta["selection"] = selection
    runner.save(args.out / "manifest.json.gz", meta)
    anchors = anchor_records() if args.stage == "anchor" else {}
    with ThreadPoolExecutor(args.workers) as pool:
        list(
            pool.map(
                lambda key: measure(key, args.stage, anchors, args.out),
                design(args.stage),
            )
        )
    check(meta["binary"] == checksum(BIN), "native binary changed")


if __name__ == "__main__":
    main()
