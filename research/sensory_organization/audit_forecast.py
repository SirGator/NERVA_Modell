"""Reconstruct actuator and forecast decisions directly from timestamps without the task scorer."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from .trials import read


def infer(log, ports, lamps):
    triggers = [cell - 640 for cell, t in log["before"] if 640 <= cell < 644]
    if len(triggers) == 1 and triggers[0] in ports[:2]:
        action = ports[:2].index(triggers[0])
    else:
        action = None
    if log["action"] != action:
        raise ValueError("different movement")
    active = {cell - 916 for cell, t in log["before"] if 916 <= cell < 948 and 0 < t <= 3300}
    left = len(active & lamps)
    right = len(active - lamps)
    signal = "quiet" if left < 4 and right < 4 else "ambiguous"
    if left >= max(4, right + 2):
        signal = 0
    if right >= max(4, left + 2):
        signal = 1
    return action, signal


def count(batches, ports, lamps, opposite):
    for tests in batches:
        if len(tests) != 32 or any(x["before"] != tests[0]["before"] for x in tests[29:]):
            raise ValueError("missing or different pre-feedback trials")
    blanks = [infer(t[i], ports, lamps)[1] for t in batches for i in range(24, 28)]
    rates = {}
    for label, offset in (("seen", 0), ("new", 12)):
        stats = Counter()
        worked = []
        for i in range(offset, offset + 12):
            required = [0, 0, 1, 1][i % 4] ^ opposite
            native = [infer(x[i], ports, lamps) for x in batches]
            if native[0][0] != native[1][0]:
                raise ValueError("environment changed initial movement")
            action = native[0][0]
            stats["policy"] += required == action
            stats["performed"] += action is not None
            correct = []
            for w, (_, signal) in enumerate(native):
                expected = (
                    None
                    if action is None
                    else [action, 1 - action, 1 - action, action][2 * w + i % 2]
                )
                if batches[w][i]["lamp"] != expected:
                    raise ValueError("unexpected physical effect")
                stats["accuracy"] += signal == expected
                stats["wrong"] += signal in (0, 1) and signal != expected
                for flag in ("quiet", "ambiguous"):
                    stats[flag] += signal == flag
                correct.append(signal == expected)
            stats["anticipation"] += all(correct)
            worked.append(all(correct) and required == action)
            stats["activity"] += sum(788 <= neuron < 916 for neuron, t in batches[0][i]["before"])
        keys = (
            "policy",
            "performed",
            "anticipation",
            "activity",
            "accuracy",
            "wrong",
            "quiet",
            "ambiguous",
        )
        rates[label] = {key: stats[key] / (12 if key in keys[:4] else 24) for key in keys}
        rates[label].update(
            both=mean(worked),
            complete=mean(all(worked[i : i + 4]) for i in [0, 4, 8]),
            false_alarm=mean(v in (0, 1) for v in blanks),
        )
    return rates


def audit(rows, estimates, confirmation):
    scores = defaultdict(list)
    checked = 0
    cases = set()
    for trial in rows:
        meta = trial["description"]
        n = meta["seed"]
        name = meta["name"]
        if (n, name) in cases:
            raise ValueError("repeated family")
        cases.add((n, name))
        ports = list(range(4))
        random.Random(f"ports/{n}").shuffle(ports)
        ids = list(range(32))
        random.Random(f"senses/{n}").shuffle(ids)
        worlds = [r["response"]["forecast"]["batches"] for r in trial["records"]]
        for j, d in enumerate((400, 10400)):
            tally = count(
                [w[j]["tests"] for w in worlds], ports, set(ids[:16]), meta["spec"].get("swap", 0)
            )
            for stage, values in tally.items():
                reference = estimates["starts"][str(n)][name][f"{d}-{stage}"]
                for key, v in values.items():
                    if abs(v - reference[key]) > 1e-10:
                        raise ValueError((n, name, d, stage, key))
                    checked += 1
                if j == 0 and stage == "new":
                    key = name.rsplit("-", 1)[0] if confirmation else name
                    scores[n, key].append(values["both"])
    if cases != {(int(n), k) for n, arms in estimates["starts"].items() for k in arms}:
        raise ValueError("incomplete raw material")
    if confirmation:
        idx = np.random.default_rng(20261230).integers(32, size=(99999, 32))
        for ref in ("scrambled", "mix1"):
            delta = []
            for n in range(30040, 30072):
                if len(scores[n, "bundle"]) != 2 or len(scores[n, ref]) != 2:
                    raise ValueError("missing motor assignment")
                delta.append(mean(scores[n, "bundle"]) - mean(scores[n, ref]))
            point = estimates["primary"][ref]
            limits = np.quantile(np.array(delta)[idx].mean(axis=1), [0.0125, 0.9875])
            if abs(point["mean"] - mean(delta)) > 1e-10 or not np.allclose(
                limits, point["interval"], rtol=0, atol=1e-10
            ):
                raise ValueError("different main comparison")
    return {
        "runs": len(rows) * 2,
        "checks": checked,
        "switches": len(rows) * 48,
        "prefix_controls": len(rows) * 12,
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--confirmation", action="store_true")
    args = p.parse_args()
    print(audit(read(args.archive), read(args.estimates), args.confirmation))
