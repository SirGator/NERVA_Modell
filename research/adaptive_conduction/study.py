"""Paired exposure and isolated audits for local conduction development."""

import argparse
import itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ndm0 import host
from ndm_choice.analysis import check
from neural_scaling import runner
from representation_capacity.stimuli import pack
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
BIN = LAB / "target/release/examples/adaptive_conduction"
LIMIT = 240
DESIGN = {
    "screen": (range(90401, 90404), range(90411, 90414)),
    "confirm": (range(90421, 90427), range(90431, 90435)),
}


def design(stage):
    return itertools.product(*DESIGN[stage])


def material(seed, family):
    stimuli = pack(
        family, 16, True, exclusive=0, train_repetitions=8, pulses_per_address=2
    )
    return {
        "seed": seed,
        "family": family,
        "exposure": [v.pulses for seq in stimuli.exposure for v in seq.frames],
        "references": [[v.pulses for v in seq.frames] for seq in stimuli.references],
        "probes": [[v.pulses for v in seq.frames] for seq in stimuli.probes],
    }


def measure(key, dest):
    request = material(*key)
    obs, cost = host.execute(request, LIMIT, BIN)
    seed, family = key
    check(obs is not None, f"Native conduction failed {seed}/{family}: {cost}")
    runner.save(
        dest / f"{seed}-{family}.json.gz",
        {
            "seed": seed,
            "family": family,
            "inputs": runner.digest(request),
            "sha": runner.digest(obs),
            "result": obs,
            "cost": cost,
        },
    )
    print(seed, family, cost["cpu_us"], flush=True)


def provenance(stage, workers):
    meta = host.metadata(workers, LIMIT)
    meta.update(
        stage=stage,
        binary=checksum(BIN),
        build="cargo build --offline --locked --release --example adaptive_conduction",
    )
    for path in (
        Path(__file__),
        HERE / "PLAN.md",
        HERE / "native.rs",
        LAB / "examples/adaptive_conduction.rs",
        LAB / "relay_transfer/circuit.rs",
        LAB / "activity_regulation/circuit.rs",
        LAB / "representation_capacity/native.rs",
        LAB / "representation_capacity/stimuli.py",
        LAB / "cortex_timing/native.rs",
    ):
        meta["source"][str(path.relative_to(LAB.parents[1]))] = checksum(path)
    return meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=DESIGN)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=8)
    parser.add_argument("--selection", type=Path)
    args = parser.parse_args()
    choice = runner.load(args.selection) if args.selection else None
    check(
        args.stage != "confirm" or (choice and choice["arm"] in ("aligned", "spread")),
        "pilot decision required",
    )
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    meta = provenance(args.stage, args.workers)
    meta["selection"] = choice
    runner.save(args.out / "manifest.json.gz", meta)
    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(lambda key: measure(key, args.out), design(args.stage)))
    check(meta["binary"] == checksum(BIN), "native host changed")


if __name__ == "__main__":
    main()
