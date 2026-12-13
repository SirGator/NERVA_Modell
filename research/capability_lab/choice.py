"""Evaluate the same recorded inputs as stable exceptions or as mistaken instruction."""

import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from .experiment import check, rng, dump, signature, save, read
from .hierarchy import digits, labels, partition, protocol, supports
from .score import interval, summary

SEEDS = range(12301, 12317)


def exceptions(seed):
    a, b, _, _ = partition(seed)
    draw = rng(seed, "revisions")
    return [draw.choice(sorted(i for i in a + b if i // 16 == x)) for x in range(16)]


def task(seed):
    cfg = protocol(seed, "aligned", "rule")
    revisions = {tuple(digits(i)) for i in exceptions(seed)}
    for stage in cfg["lessons"]:
        for lesson in stage:
            lesson[1] ^= int(tuple(lesson[0]) in revisions)
    return cfg


def call(binary, command, rows):
    payload = b"".join(dump(x) + b"\n" for x in rows)
    run = subprocess.run(
        [binary.resolve(), command], input=payload, stdout=subprocess.PIPE, check=True
    )
    records = [json.loads(line) for line in run.stdout.splitlines()]
    check(len(records) == len(rows), "incomplete simulation")
    return records


def collect(binary, seeds):
    requests = [task(seed) for seed in seeds]
    sims = call(binary, "hierarchy", requests)
    # This is the entire interface. Neither identifiers nor membership
    # flags nor desired answers are passed to the seven relay cells.
    channels = [[values[:4] for values in sim["states"][1]["volts"]] for sim in sims]
    responses = call(binary, "relay", channels)
    backwards = call(binary, "relay", [x[::-1] for x in channels])
    result = {}
    for seed, request, sim, signals, answer, reverse in zip(
        seeds, requests, sims, channels, responses, backwards, strict=True
    ):
        check([x[::-1] for x in reverse] == answer, "order-sensitive motor state")
        result[str(seed)] = dict(
            request=signature(request), simulation=sim, interface=signature(signals), spikes=answer
        )
    return result


def selection(bits):
    # Reject silence and simultaneous motor spikes.
    return np.array([{0: -1, 1: 0, 2: 1, 3: -1}[v & 3] for v in bits])


def decode_record(seed, item):
    check(item["request"] == signature(task(seed)), "different instruction")
    a, b, u, v = partition(seed)
    w = item["simulation"]
    state = w["states"][1]
    check(
        w["neurons"] == 182 and w["contacts"] == 5248 and len(supports(w["before"])) == 32,
        "architecture",
    )
    check(len(supports(state["inner"])) == 160, "occupancy")
    channels = [s[:4] for s in state["volts"]]
    check(item["interface"] == signature(channels), "different currents")
    volts = np.asarray(state["volts"], dtype=np.float32)
    check(volts.shape == (256, 6) and np.isfinite(volts).all(), "input")
    coupled, cut = item["spikes"]
    for raw in (coupled, cut):
        check(len(raw) == 256 and all(0 <= x < 8 for x in raw), "motor code")
        check({i for i, x in enumerate(raw) if x & 4} == set(a + b), "inhibitory selectivity")
    check((volts[u + v, 2:4] == 0).all(), "stale episode")
    predictions = {"inhibited": selection(coupled), "cut": selection(cut)}
    for k, j in (("lower", 0), ("upper", 2), ("mixed", 4)):
        predictions[k] = (volts[:, j + 1] > volts[:, j]).astype(int)
    return predictions


def metrics(seed, answers):
    a, b, u, v = partition(seed)
    flip = exceptions(seed)
    stable = sorted(set(a + b) - set(flip))
    normal = np.array(labels(seed, "rule"))
    target = normal.copy()
    target[flip] = 1 - target[flip]
    check(len(stable) == 112 and len(flip) == 16, "unexpected exception count")
    result = {}
    for key, p in answers.items():
        valid = p >= 0
        correct = p == target
        clean = p == normal
        check(
            np.array_equal(correct[flip].astype(int) + clean[flip], valid[flip].astype(int)),
            "collision bound",
        )
        result[key] = dict(
            overall=correct.mean(),
            mistake=clean.mean(),
            exceptions=correct[flip].mean(),
            repair=clean[flip].mean(),
            remaining=correct[stable].mean(),
            transfer=correct[u + v].mean(),
            coverage=valid.mean(),
            old=correct[a].mean(),
            fresh=correct[b].mean(),
        )
    return result


def evaluate(records):
    rows = [metrics(seed, decode_record(seed, records[str(seed)])) for seed in SEEDS]
    draws = np.random.default_rng(12331).integers(len(rows), size=(2000, len(rows)))

    def diff(key):
        return interval(np.array([r["inhibited"][key] - r["mixed"][key] for r in rows]), draws)

    return dict(
        n=len(rows) * 256,
        primary=diff("overall"),
        noise=diff("mistake"),
        table={k: summary([r[k] for r in rows]) for k in rows[0]},
    )


def run(binary, out):
    saved = out / "pulses.json.gz"
    save(saved, collect(binary, SEEDS))
    report = evaluate(read(saved))
    with (out / "report.json").open("xb") as file:
        file.write(dump(report) + b"\n")
    print(report["primary"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("out", type=Path)
    run(**vars(p.parse_args()))
