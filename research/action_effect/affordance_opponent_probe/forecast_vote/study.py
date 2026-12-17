"""Fresh paired replication, with a different native host and equal anatomical budgets."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from time import monotonic

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from .. import fixture, study as base


HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
BINARY = "3ab6834b476ebc2bda2c37c84f0cbddf54a94605d782f8c327569d1c4cf5946d"
SEEDS = range(95411, 95417)
ARMS = ("gated", "direct", "frozen")


def sources():
    files = (HERE / "PLAN.md", Path(__file__))
    return base.sources() | {str(p.relative_to(fixture.LAB)): checksum(p) for p in files}


def archive(seed):
    return OUT / f"native-{seed}.json.gz"


def requests(seed, pair, arm, data):
    for name, payload in base.requests(seed, pair, "frozen" if arm == "frozen" else "learned", data):
        if name == "init":
            payload = payload | {"early_vote_requires_forecast": arm != "direct"}
        yield name, payload


def measure(binary, seed, pair, arm, data):
    inputs, outputs = {}, {}
    with base.host(binary) as send:
        for name, payload in requests(seed, pair, arm, data):
            inputs[name] = runner.digest(payload)
            outputs[name] = send(payload)
    require(outputs["repeat_anchor"] == outputs["intact-0"], "unstable probe")
    require((outputs["init"]["cells"], outputs["init"]["contacts"]) == (11_165, 1_208_092),
            "different graph")
    return {"seed": seed, "center": pair.center, "arm": arm, "binding": base.binding(seed),
            "inputs": inputs, "outputs": outputs}


def execute(mode, binary, scratch, seeds, workers):
    require(1 <= workers <= 8 and set(seeds) <= set(SEEDS), "execution limits")
    replay = mode == "replay"
    host = checksum(binary)
    if not replay:
        require(host == BINARY and not scratch.is_relative_to(fixture.LAB.parent),
                "use registered measurement host and a separate work directory")
        scratch.mkdir(exist_ok=True, parents=True, mode=0o700)
        OUT.mkdir(exist_ok=True)
    elif host != BINARY:
        print("Independent build. Checking all inputs and native replies.", flush=True)
    signature = {"host": BINARY, "sources": sources()}
    data = fixture.fixtures()
    started = monotonic()
    print(mode, host, workers, "workers", flush=True)

    def launch(case):
        seed, pair, arm = case
        name = f"{seed}-{pair.center}-{arm}"
        partial = scratch / f"{name}.json.gz"
        begun = monotonic()
        if not replay and partial.exists():
            previous = runner.load(partial)
            require(all(previous[k] == value for k, value in signature.items()), "stale session")
            record = previous["record"]
            require((record["seed"], record["center"], record["arm"]) == (seed, pair.center, arm),
                    "wrong session")
            return record
        try:
            record = measure(binary, seed, pair, arm, data)
        except Exception as error:
            if not replay:
                runner.save(scratch / f"failure-{name}.json", signature | {"error": str(error)})
            raise
        if not replay:
            runner.save(partial, signature | {"record": record})
        print(seed, data[2][pair.center], arm, f"{monotonic() - begun:.2f} s", flush=True)
        return record

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for seed in seeds:
            cases = list(product((seed,), base.centers(data), ARMS))
            if mode == "smoke":
                cases = cases[:1]
            path = archive(seed)
            require(path.exists() == replay, "preserve session archive")
            bundle = signature | {"records": list(pool.map(launch, cases))}
            require(signature["sources"] == sources() and checksum(binary) == host, "sources changed")
            if mode == "record":
                runner.save(path, bundle)
            elif replay:
                require(bundle == runner.load(path), "replay mismatch")
            print("finished", seed, f"{monotonic() - started:.2f} s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("smoke", "record", "replay"))
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    require(args.scratch or args.command == "replay", "private work directory required")
    require(args.command != "smoke" or args.seed is None, "fixed first session")
    seeds = [SEEDS[0]] if args.command == "smoke" else ([args.seed] if args.seed is not None else SEEDS)
    execute(args.command, args.binary.resolve(strict=True), (args.scratch or Path.cwd()).resolve(),
            seeds, args.workers)


if __name__ == "__main__":
    main()
