"""Generate the same prefix for all conditions. Never pass scoring keys to the network."""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import random
import subprocess
import time

INPUTS = ("direct", "duplicate", "coincidence")
RATES = ("native", "quarter", "seal", "adaptive")
GROUPS = ("untouched", "noise", "switch", "new")
SEEDS = range(6231, 6263)
TIMES = (0, 1, 2, 3, 4, 6)
N = 32


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def make(seed):
    rng = random.Random(seed)
    cues = rng.sample(list(itertools.product(range(8), repeat=4)), N*4)
    labels = []
    for _ in GROUPS:
        labels.extend(rng.sample([0, 1]*(N//2), N))

    def exposure(groups, change):
        examples = []
        for g in groups:
            for i in range(g*N, (g+1)*N):
                last = labels[i] ^ int(change and g in (1, 2))
                examples.append(dict(earlier=1-last, cue=cues[i], later=last))
        rng.shuffle(examples)
        return examples

    old = [row for _ in range(4) for row in exposure([0, 1, 2], False)]
    conflict = [exposure([1, 2, 3], True) for _ in range(2)]
    repeated = [exposure([2, 3], True) for _ in range(4)]
    blocks = [old, *conflict, repeated[0], repeated[1], repeated[2]+repeated[3]]
    return dict(blocks=blocks, probes=cues), labels


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, record):
    part = path.with_suffix(".part")
    require(not path.exists(), "would overwrite an existing result")
    with part.open("x") as f:
        json.dump(record, f, allow_nan=False, separators=(",", ":"), sort_keys=True)
    part.rename(path)


def run(binary, out, seeds=SEEDS, inputs=INPUTS, rates=RATES):
    model = digest(binary)
    start = time.perf_counter()
    for seed in seeds:
        source, _ = make(seed)
        save(out/f"{seed}-events.json", source)
        for input_kind in inputs:
            def invoke(rate):
                return json.dumps(dict(input=input_kind, rate=rate, **source), separators=(",", ":"))
            request = "\n".join(map(invoke, rates)) + "\n"
            record = subprocess.check_output([binary.resolve(), "plastic"], input=request, text=True)
            for rate, line in zip(rates, record.splitlines(), strict=True):
                data = json.loads(line)
                require(len(data["blocks"]) == len(TIMES), "incomplete probe blocks")
                save(out/f"{seed}-{input_kind}-{rate}.json", data)
        print(seed, round(time.perf_counter() - start, 2), flush=True)
        require(digest(binary) == model, "binary changed during study")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    run(args.binary, args.out)
