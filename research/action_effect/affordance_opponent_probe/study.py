"""Reproduce the two-predecessor NERVA probe from recorded physical input only."""

import argparse
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from itertools import product
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory
from time import monotonic

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from . import fixture


KEYS = fixture.KEYS
ARMS = ("learned", "frozen")
CONDITIONS = ("intact", "cut", "absent", "swapped", "permuted")


def binding(seed):
    return Random(seed ^ 0xC824BCA4).sample(KEYS, 4)


def schedule(seed):
    order = Random(seed ^ 0x746B115A)
    for _ in range(8):
        yield from order.sample(KEYS, 4)


def centers(data):
    return [p for p in data[4] if p.panel in ("twin", "repeat")]


def requests(seed, pair, arm, data):
    """All control labels are returned separately, never serialized onto the model stream."""
    measured, maps, _, routes, _, permutation, _ = data
    keys = binding(seed)
    q = pair.center
    _, tones, transitions = measured["original"]
    wait = {"op": "probe", "tonic": tones[q], "trace_motor": "wait", "trace": []}
    yield "init", {"op": "init", "seed": seed, "learning": arm == "learned", "ports": 4, "relay": True}
    yield "before", wait
    for n, key in enumerate(schedule(seed), 1):
        yield f"acquire-{n}", {"op": "experience", "tonic": tones[q], "motor": keys.index(key),
                               "pulses": transitions[q, key][1]}
    yield "after_wait", wait
    for direction, (p, q, r) in enumerate(pair.directions()):
        incoming, trace = routes["original"][p, q]
        channel = keys.index(incoming)
        present = {"op": "probe", "tonic": tones[q], "trace_motor": channel, "trace": trace}
        if direction == 0:
            anchor = present
        yield f"intact-{direction}", present
        if arm == "frozen":
            continue
        yield f"cut-{direction}", present | {"relay": False}
        yield f"absent-{direction}", present | {"trace": []}
        yield f"swapped-{direction}", present | {"trace": routes["original"][r, q][1]}
        yield f"permuted-{direction}", present | {"trace": routes["original"][permutation[p, q]][1]}
        for view in fixture.VIEWS[1:]:
            source, current = maps[view][p], maps[view][q]
            key, variant_trace = routes[view][source, current]
            require(key == incoming, "unexpected physical remapping")
            yield f"{view}-{direction}", present | {"tonic": measured[view][1][current],
                                                     "trace": variant_trace}
    yield "repeat_anchor", anchor


@contextmanager
def host(binary):
    with TemporaryDirectory(prefix="arrival-opponent-") as work, Popen(
        [binary], cwd=work, stdin=PIPE, stdout=PIPE, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
    ) as proc:
        def request(payload):
            reply = exchange(proc, payload)
            require(reply.get("op") == payload["op"], f"native request rejected: {reply}")
            return reply

        try:
            yield request
        finally:
            proc.stdin.close()
        require(proc.wait(timeout=30) == 0, "native process failed")


def run_case(binary, seed, pair, arm, data):
    inputs, outputs = {}, {}
    with host(binary) as request:
        for tag, payload in requests(seed, pair, arm, data):
            inputs[tag] = runner.digest(payload)
            outputs[tag] = request(payload)
    require(outputs["repeat_anchor"] == outputs["intact-0"], "probes mutated the acquired state")
    return {"seed": seed, "center": pair.center, "arm": arm, "binding": binding(seed),
            "inputs": inputs, "outputs": outputs}


def sources():
    files = (Path(__file__), fixture.HERE / "PRIORITY.md", fixture.OUT / "topology.csv")
    return fixture.sources() | {str(path.relative_to(fixture.LAB)): checksum(path) for path in files}


def archive(seed):
    return fixture.OUT / f"native-{seed}.json.gz"


def run(mode, binary, scratch, workers, one_seed=None):
    """Persist each complete host session. Partial runs cannot be mistaken for a full archive."""
    require(1 <= workers <= 6, "worker limit")
    require(mode in ("smoke", "record", "replay"), "invalid study mode")
    require(mode == "replay" or not scratch.is_relative_to(fixture.LAB.parent),
            "keep partial sessions outside the repository")
    data = fixture.fixtures()
    elements = list(product(fixture.SEEDS, centers(data), ARMS))
    if mode == "smoke":
        elements = elements[:1]
    if one_seed is not None:
        require(mode == "replay" and one_seed in fixture.SEEDS, "single seed only during audit")
        elements = [case for case in elements if case[0] == one_seed]
    seeds = sorted({case[0] for case in elements})
    signature = {"sources": sources(), "host": checksum(binary)}
    if mode != "replay":
        scratch.mkdir(mode=0o700, parents=True, exist_ok=True)
        for seed in seeds:
            require(not archive(seed).exists(), "preserve archived sessions")
    else:
        for seed in seeds:
            stored = runner.load(archive(seed))
            require(stored["sources"] == signature["sources"], "replay source mismatch")
            if stored["host"] != signature["host"]:
                print("Independent build. Checking every recorded request and output.", flush=True)

    def launch(case):
        seed, pair, arm = case
        name = f"{seed}-{pair.center}-{arm}"
        partial = scratch / f"{name}.json.gz"
        begun = monotonic()
        if mode != "replay" and partial.exists():
            saved = runner.load(partial)
            require(all(saved[k] == value for k, value in signature.items()), "stale partial run")
            item = saved["record"]
            require((item["seed"], item["center"], item["arm"]) == (seed, pair.center, arm),
                    "wrong study fragment")
            return item
        try:
            item = run_case(binary, seed, pair, arm, data)
        except Exception as error:
            if mode != "replay":
                runner.save(scratch / f"failure-{name}.json", signature | {"error": str(error)})
            raise
        if mode != "replay":
            runner.save(partial, signature | {"record": item})
        print(seed, data[2][pair.center], arm, f"{monotonic() - begun:.2f} s", flush=True)
        return item

    start = monotonic()
    print(mode, len(elements), "sessions, pid", os.getpid(), "binary", signature["host"], flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for seed in seeds:
            subset = [case for case in elements if case[0] == seed]
            batch = signature | {"records": list(pool.map(launch, subset))}
            require(signature == {"sources": sources(), "host": checksum(binary)}, "changed sources")
            if mode == "record":
                runner.save(archive(seed), batch)
            elif mode == "replay":
                require(batch["records"] == runner.load(archive(seed))["records"],
                        "native replay changed")
            print("finished", seed, f"{monotonic() - start:.2f} s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("smoke", "record", "replay"))
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--scratch", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    require(args.scratch or args.command == "replay", "private work directory required")
    run(args.command, args.binary.resolve(strict=True), (args.scratch or Path.cwd()).resolve(),
        args.workers, args.seed)


if __name__ == "__main__":
    main()
