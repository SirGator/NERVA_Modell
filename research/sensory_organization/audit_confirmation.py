"""Re-score the hemisphere studies from motor times using only the standard library."""

import gzip
import json
import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path

ARMS = {"h1b0", "h16b3", "h4b3", "h4-layers", "h1-layers", "no-inner", "fixed-inner", "label16"}


def fires(response):
    times = response["motor"]
    if len(times) != 32 or any(type(t) != int or not 0 <= t <= 64000 for t in times):
        raise ValueError("invalid timestamps")
    scores = Counter(j // 8 for j, t in enumerate(times) if t)
    first, second, *_ = sorted([scores[j] for j in range(4)], reverse=True)
    if first == 0:
        return None
    if first == second:
        return -1
    return scores.most_common(1)[0][0]


def recount(raw, required=None):
    outcomes = defaultdict(Counter)
    found = set()
    for trial in raw:
        cfg = trial["description"]
        arm, order = cfg["name"].rsplit("-", 1)
        seed = cfg["seed"]
        ident = arm, order, seed
        if ident in found:
            raise ValueError("duplicate trial")
        found.add(ident)
        ports = list(range(4))
        random.Random(f"ports/{seed}").shuffle(ports)
        stats = outcomes[arm, seed]
        answers = {}
        for w, record in enumerate(trial["records"]):
            phases = record["response"]["series"]
            if [r["step"] for r in phases] != [0, 36, 72]:
                raise ValueError("unexpected time grid")
            for j, phase in enumerate(phases):
                panel = phase["responses"]
                if len(panel) != 25 or fires(panel[-1]) is not None:
                    raise ValueError("invalid panel or active blank")
                for q, r in enumerate(panel[:-1]):
                    answers[w, j, q] = fires(r)
        if len(answers) != 288:
            raise ValueError("missing world")
        for q in range(24):
            pair, letter = divmod(q % 4, 2)
            worlds = [(0, 1), (2, 3)] if pair == 0 else [(0, 2), (1, 3)]
            initial = (order == "ab") == (pair == 0)
            for x, y in worlds:
                desired = (ports[2 * pair + letter], ports[2 * pair + 1 - letter])
                right = [(answers[x, j, q], answers[y, j, q]) == desired for j in (0, 1, 2)]
                if right[0] or (right[1] and not initial):
                    raise ValueError("association before exposure")
                if arm.startswith("frozen-") and any(right):
                    raise ValueError("learned in frozen arm")
                if q < 12:
                    stats["known"] += right[2]
                    continue
                stats["both"] += right[2]
                for w, expected in zip((x, y), desired, strict=True):
                    value = answers[w, 2, q]
                    stats["accuracy"] += int(value == expected)
                    stats["silent"] += int(value is None)
                    stats["tie"] += int(value == -1)
                if initial:
                    stats["acquire"] += right[1]
                    stats["old"] += right[2]
                    stats[("missed", "gained", "lost", "kept")[right[1] * 2 + right[2]]] += 1
                else:
                    stats["new"] += right[2]
    if required is None:
        required = {
            (prefix + name, order, s)
            for prefix in ("", "frozen-")
            for name in ARMS
            for order in ("ab", "ba")
            for s in range(29100, 29148)
        }
    if found != required:
        raise ValueError("unexpected cohort")
    return outcomes


def size_panel():
    arms = [f"n{x}-{b}" for x in (60, 80, 120, 160, 240, 320, 360, 400, 420) for b in (0, 1, 3)]
    arms.extend(f"n{x}-from_{side}" for x in (120, 240, 360) for side in ("left", "right"))
    return {(arm, order, s) for arm in arms for order in ("ab", "ba") for s in range(29500, 29532)}


def compare(raw, estimates, required=None):
    outcomes = recount(raw, required)
    if set(outcomes) != {(arm, int(s)) for arm, row in estimates["starts"].items() for s in row}:
        raise ValueError("unmatched estimates")
    fields = (
        "known",
        "both",
        "accuracy",
        "tie",
        "silent",
        "old",
        "new",
        "acquire",
        "kept",
        "gained",
        "lost",
        "missed",
    )
    for (arm, seed), stats in outcomes.items():
        for key in fields:
            size = (
                48
                if key in ("known", "both")
                else 96
                if key in ("accuracy", "tie", "silent")
                else 24
            )
            if abs(stats[key] / size - estimates["starts"][arm][str(seed)][key]) > 1e-10:
                raise ValueError((arm, seed, key))
    return {
        "starts": len({s for arm, s in outcomes}),
        "arm_starts": len(outcomes),
        "independent_checks": len(outcomes) * len(fields),
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("estimates", type=Path)
    p.add_argument("--sizes", action="store_true")
    args = p.parse_args()
    print(
        compare(
            json.loads(gzip.decompress(args.archive.read_bytes())),
            json.loads(
                gzip.decompress(args.estimates.read_bytes())
                if args.estimates.suffix == ".gz"
                else args.estimates.read_bytes()
            ),
            size_panel() if args.sizes else None,
        )
    )
