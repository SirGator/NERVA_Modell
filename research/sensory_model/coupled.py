"""Audit one coupled sensory graph across all visual, selection and forecast interventions."""

import json
import lzma
import subprocess
import time
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

from sensory_organization.trials import digest, encode, read, write

from .build import REVISION
from .cohort import FILTERS, records
from .coupled_inputs import KINDS, build
from .region_delay import compare
from .region_interaction import BITS, four_way, interaction

ROOT = Path(__file__).parent / "results"
ARCHIVE = ROOT / "coupled.jsonl.xz"
REPORT = ROOT / "coupled-estimates.json.gz"
SEEDS = range(33000, 33024)
ARMS = (*range(16), 31)
DEADLINE = 10600


def generate(binary, workers, destination, *, transfer=False):
    """Write all 24 starts in order, even when their processes finish out of order."""
    engine = sha256(binary.read_bytes()).hexdigest()

    def simulate(seed):
        job, _ = build(seed, transfer=transfer)
        raw = subprocess.check_output([binary, "--coupled"], input=encode(job))
        record = json.loads(raw)
        if record["seed"] != seed:
            raise ValueError("incorrect simulator response")
        record.update(input_sha256=digest(job), framework=REVISION, engine=engine)
        print(f"start {seed} completed", flush=True)
        return encode(record)

    destination.parent.mkdir(exist_ok=True, parents=True)
    with (
        ThreadPoolExecutor(max_workers=workers) as pool,
        NamedTemporaryFile(dir=destination.parent, suffix=".jsonl.xz") as tmp,
    ):
        with lzma.open(tmp, "wb", filters=FILTERS) as stream:
            for line in pool.map(simulate, SEEDS):
                stream.write(line + b"\n")
        if destination.exists():
            # Builds at another absolute location can have different binary hashes.
            for a, b in zip(records(Path(tmp.name)), records(destination), strict=True):
                if (a | {"engine": None}) != (b | {"engine": None}):
                    raise ValueError("different results in existing archive")
        else:
            destination.hardlink_to(tmp.name)


def prediction(trial, banks):
    active = {i - 951 for i, t in trial["spikes"] if i >= 951 and t <= DEADLINE}
    votes = [len(active.intersection(bank)) for bank in banks]
    if max(votes) < 4:
        return "weak"
    if abs(votes[1] - votes[0]) < 2:
        return "ambiguous"
    return int(votes[1] > votes[0])


def score(pair, label, job):
    triggers, other = (
        [i - 675 for i, t in r["spikes"] if 675 <= i < 679 and t <= DEADLINE] for r in pair
    )
    if triggers != other:
        raise ValueError("the physical action changed between lamp worlds")
    target = label["target"]
    guesses = [prediction(t, job["senses"]) for t in pair]
    if target is None:
        moved = not triggers
        joint = moved and all(isinstance(p, str) for p in guesses)
    else:
        moved = triggers == [job["outputs"][target]]
        joint = moved and guesses == [target ^ label["state"] ^ w for w in range(2)]
    return {
        "n": 1,
        "motor": int(moved),
        "joint": int(joint),
        "silent": int(not triggers),
        "multiple": int(len(triggers) > 1),
        "single": int(len(triggers) == 1),
        "weak": int(moved and "weak" in guesses),
        "ambiguous": int(moved and "weak" not in guesses and "ambiguous" in guesses),
        "wrong": int(moved and not joint and all(isinstance(p, int) for p in guesses)),
    }


def upstream(trials):
    return [[x for x in t["spikes"] if x[0] < 679] for t in trials]


def check(row, seed, *, transfer=False):
    job, labels = build(seed, transfer=transfer)
    if (
        row["seed"],
        row["input_sha256"],
        row["framework"],
        row["deadline"],
        row["cells"],
        row["contacts"],
    ) != (seed, digest(job), REVISION, DEADLINE, 983, 27120) or len(row["training"]) != len(
        job["lessons"]
    ):
        raise ValueError("unmatched experiment, revision or graph")
    tests, histories = {}, {}
    for world, (split, invert) in zip(
        row["worlds"], ((False, False), (False, True), (True, False), (True, True)), strict=True
    ):
        if (world["split"], world["invert"]) != (split, invert):
            raise ValueError("unmatched worlds")
        exposure = world["exposure"]
        if len(exposure) != len(job["exposure"]) or not any(t["changes"] for t in exposure):
            raise ValueError("missing exposure or no learning")
        history = upstream(exposure)
        if histories.setdefault("train", history) != history:
            raise ValueError("forecast treatment changed training movements")
        for group, arm in zip(world["groups"], (a for a in ARMS if a & 1 == split), strict=True):
            trials = group["tests"]
            if arm != group["arm"] or len(trials) != len(labels):
                raise ValueError("wrong number or order of tests")
            for t in trials:
                events = t["spikes"]
                if (
                    t["changes"]
                    or events != sorted(events)
                    or len({i for i, _ in events}) != len(events)
                    or any(
                        not 0 < t <= 64000
                        or not (
                            192 <= i < 224 or 608 <= i < 679 or 807 <= i < 823 or 951 <= i < 983
                        )
                        for i, t in events
                    )
                ):
                    raise ValueError("test update or invalid spike record")
            history = upstream(trials)
            if histories.setdefault(arm & 14, history) != history:
                raise ValueError("downstream condition changed upstream behavior")
            tests[arm, invert] = trials
    result = {}
    for arm in ARMS:
        counts = {k: Counter() for k in (*KINDS, "present")}
        for label, a, b in zip(labels, tests[arm, False], tests[arm, True], strict=True):
            outcome = score((a, b), label, job)
            counts[label["kind"]].update(outcome)
            if label["target"] is not None:
                counts["present"].update(outcome)
        result[arm] = counts
    return result


def contrasts(values, draws, denominator):
    # Subtract integer hit counts before dividing. Tiny rounding errors in
    # a sum of rates would turn ties into spurious gains or losses.
    effects = {f"15-{a}": compare(values, 15, a, draws) for a in (0, 14, 13, 11, 7, 31)}
    for a, b in combinations(BITS, 2):
        effects[f"{a}x{b}"] = compare(interaction(values, a, b), 0, 1, draws)
    effects["1x2x4x8"] = compare(four_way(values), 0, 1, draws)
    for effect in effects.values():
        for key in ("first", "second", "delta"):
            effect[key] /= denominator
        effect["interval"] = [x / denominator for x in effect["interval"]]
    return effects


def estimate(rows, *, transfer=False):
    by_seed = []
    engines = set()
    for seed, row in zip(SEEDS, rows, strict=True):
        engines.add(row["engine"])
        by_seed.append(check(row, seed, transfer=transfer))
    if len(engines) != 1:
        raise ValueError("different builds in the same cohort")
    draws = np.random.default_rng(33000).integers(len(SEEDS), size=(100000, len(SEEDS)))
    totals = {str(a): {} for a in ARMS}
    effects = {}
    for kind in (*KINDS, "present"):
        for arm in ARMS:
            total = Counter()
            for item in by_seed:
                total.update(item[arm][kind])
            totals[str(arm)][kind] = dict(total)
        effects[kind] = {}
        for key in ("motor", "joint"):
            data = {a: np.array([item[a][kind][key] for item in by_seed]) for a in ARMS}
            effects[kind][key] = contrasts(data, draws, by_seed[0][0][kind]["n"])
    return {"counts": totals, "effects": effects, "seeds": list(SEEDS)}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--transfer", action="store_true", help="Show the question in the new view as well"
    )
    args = parser.parse_args()
    args.archive = args.archive or (
        ROOT / "coupled-transfer.jsonl.xz" if args.transfer else ARCHIVE
    )
    args.report = args.report or (
        ROOT / "coupled-transfer-estimates.json.gz" if args.transfer else REPORT
    )
    if args.binary:
        started = time.monotonic()
        generate(args.binary, args.workers, args.archive, transfer=args.transfer)
        print(f"simulation and compression {time.monotonic() - started:.1f} s")
    results = estimate(records(args.archive), transfer=args.transfer)
    if args.report.exists():
        if read(args.report) != results:
            raise ValueError("saved estimates disagree with archive")
    else:
        write(args.report, results)
    print(json.dumps(results["counts"]["15"], indent=2))
    print(json.dumps(results["effects"]["present"]["joint"], indent=2))
