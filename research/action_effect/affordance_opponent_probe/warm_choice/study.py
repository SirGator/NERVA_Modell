"""One persistent observer receiving only genuine frame impulses and acknowledged actions."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from time import monotonic

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from .. import analysis as audit, fixture, study as engine
from ..forecast_vote.study import BINARY


HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
SEEDS = range(95511, 95515)
ARMS = ("gated", "cut", "frozen", "uniform")
VIEWS = ("original", "palette")
N = 64


def warm(seed, original):
    """Last physical no-change key leaves the initial picture and no phasic history."""
    start, tonic, effects = original
    pairs = fixture.archive.schedule(seed, tonic)
    last = (start, "up")
    require(effects[last] == (start, []), "inconsistent entry point")
    pivot = pairs.index(last, 84) + 1
    return pairs[:84] + pairs[pivot:] + pairs[84:pivot]


def next_state(edges, state, key):
    return (state, []) if key == "wait" else edges[state, key]


def run(seed, view, arm, data, request=None):
    original = data[0]["original"]
    state, tonic, edges = data[0][view]
    ports = engine.binding(seed)
    generator = Random(seed ^ 0x6E34BA18)
    init = None
    samples, records = [], []
    if arm != "uniform":
        init = request({"op": "init", "seed": seed, "ports": 4, "early_vote_requires_forecast": True,
                        "learning": arm != "frozen", "relay": arm != "cut"})
        for n, (image, key) in enumerate(warm(seed, original), 1):
            payload = {"op": "experience", "motor": ports.index(key), "tonic": original[1][image],
                       "pulses": original[2][image, key][1]}
            response = request(payload)
            audit.verify_receipt(payload, response, n, arm == "frozen")
            samples.append({"input": runner.digest(payload), "receipt": response})
    for n in range(1, N + 1):
        choice = receipt = None
        if arm == "uniform":
            key = generator.choice(fixture.KEYS)
        else:
            choice = request({"op": "propose", "tonic": tonic[state]})
            winner = audit.action(choice)
            key = "wait" if winner == "wait" else ports[winner]
        destination, pulse = next_state(edges, state, key)
        if arm != "uniform":
            payload = {"op": "feedback", "motor": winner, "pulses": pulse}
            receipt = request(payload)
            audit.verify_receipt(payload, receipt, 168 + n, arm == "frozen")
        records.append({"step": n, "before": state, "key": key, "after": destination,
                        "tonic": runner.digest(tonic[state]), "effect": runner.digest(pulse),
                        "proposal": choice, "receipt": receipt})
        state = destination
    return {"seed": seed, "view": view, "arm": arm, "ports": ports, "init": init,
            "training": samples, "steps": records}


def archive(seed):
    return OUT / f"native-{seed}.json.gz"


def sources():
    files = (HERE / "PLAN.md", Path(__file__), Path(audit.__file__))
    return engine.sources() | {str(p.relative_to(fixture.LAB)): checksum(p) for p in files}


def execute(mode, seed, binary, scratch, workers):
    replay = mode == "replay"
    digest = checksum(binary)
    if not replay:
        require(digest == BINARY and not scratch.is_relative_to(fixture.LAB.parent),
                "registered binary and separate working directory required")
        OUT.mkdir(exist_ok=True)
        scratch.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(archive(seed).exists() == replay and 1 <= workers <= 6, "preserve archive and CPU budget")
    signature = {"sources": sources(), "host": BINARY}
    data = fixture.fixtures()

    def launch(case):
        view, arm = case
        begin = monotonic()
        partial = scratch / f"{seed}-{view}-{arm}.json.gz"
        if not replay and partial.exists():
            previous = runner.load(partial)
            require(all(previous[k] == value for k, value in signature.items()), "changed partial record")
            return previous["record"]
        try:
            if arm == "uniform":
                record = run(seed, view, arm, data)
            else:
                with engine.host(binary) as send:
                    record = run(seed, view, arm, data, send)
        except Exception as error:
            if not replay:
                runner.save(scratch / f"failure-{seed}-{view}-{arm}.json", signature | {"error": str(error)})
            raise
        if not replay:
            runner.save(partial, signature | {"record": record})
        print(seed, view, arm, round(monotonic() - begin, 2), "s", flush=True)
        return record

    print(mode, seed, digest, workers, "workers", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        bundle = signature | {"episodes": list(pool.map(launch, product(VIEWS, ARMS)))}
    require(checksum(binary) == digest and sources() == signature["sources"], "changed sources")
    if replay:
        require(runner.load(archive(seed)) == bundle, "native loop mismatch")
    else:
        runner.save(archive(seed), bundle)
    print("finished", seed, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "replay"))
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--seed", type=int, choices=SEEDS)
    args = parser.parse_args()
    require(args.scratch or args.command == "replay", "separate working directory required")
    for seed in ([args.seed] if args.seed is not None else SEEDS):
        execute(args.command, seed, args.binary.resolve(strict=True), (args.scratch or Path.cwd()).resolve(),
                args.workers)


if __name__ == "__main__":
    main()
