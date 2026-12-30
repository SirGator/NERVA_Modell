"""Cross-check every original case and the motor-only, inner-only and mixed responses."""

import random
from argparse import ArgumentParser
from collections import Counter
from itertools import product
from pathlib import Path

from .audit_confirmation import fires
from .trials import read


def recount(trials, estimates, previous):
    expected = {str(s) for s in range(29820, 29868)}
    if set(estimates["starts"]) != expected or set(previous) != expected:
        raise ValueError("unmatched experimental starts")
    counts = Counter()
    seen = set()
    for trial in trials:
        meta = trial["description"]
        seed = str(meta["seed"])
        swap, variant = meta["name"].split("-")
        ident = (seed, swap, variant)
        if ident in seen:
            raise ValueError("duplicate simulation")
        seen.add(ident)
        ref = [
            r for r in previous[seed] if r["novel"] and r["role"] in "ab" and r["swap"] == int(swap)
        ]
        if len(ref) != 24:
            raise ValueError("missing reference panel")
        panels = [{p["step"]: p for p in r["response"]["series"]} for r in trial["records"]]
        conditions = {
            variant: [p[108]["responses"] for p in panels],
            variant + "_follow": [p[120]["responses"] for p in panels],
        }
        if variant == "both":
            conditions["baseline"] = [p[72]["responses"] for p in panels]
            for k in ("release", "old_both", "old_motor", "old_inner"):
                conditions[k] = [p[108]["cross"][k] for p in panels]
            counts["exact"] += sum(
                a == b for a, b in zip(conditions["baseline"], conditions["old_both"], strict=True)
            )
        ports = list(range(4))
        random.Random(f"ports/{seed}").shuffle(ports)
        for pos, case in enumerate(ref):
            q, bit = divmod(pos, 2)
            role = "a" if q < 6 else "b"
            if (case["role"], case["side"], case["background"]) != (role, q % 2, bit):
                raise ValueError("unexpected question order")
            w = (bit * 2, bit * 2 + 1) if role == "a" else (bit, bit + 2)
            goal = (q % 2) + 2 * (role == "b")

            def successes(batch, q=q, ports=ports, goal=goal, w=w):
                return sum(fires(batch[x][q + 6]) == ports[goal ^ i] for i, x in enumerate(w))

            before = successes([p[72]["responses"] for p in panels])
            old = before == 2
            acquired = role == "a" and case["status"]["acquired"] == 2
            if case["status"]["after"] != before or (
                role == "a"
                and case["status"]["acquired"] != successes([p[36]["responses"] for p in panels])
            ):
                raise ValueError("prior acquisition or first transfer differs")
            for mode, data in conditions.items():
                answer = successes(data)
                past = case["arms"]["repeat"]["ab"]
                if mode in ("both", "both_follow") and answer != (
                    past["follow"] if mode == "both_follow" else past["counts"][-1]
                ):
                    raise ValueError("repeated exposure differs from original study")
                match = answer == 2
                counts[seed, mode, role] += match
                counts[seed, mode, role + "_kept"] += old and match
                counts[seed, mode, role + "_gained"] += not old and match
                counts[seed, mode, role + "_lost"] += old and not match
                counts[seed, mode, "back"] += acquired and not old and match
                counts["tested"] += 1
                if mode == "both":
                    counts["reference"] += 1
    if seen != set(product(expected, ("0", "1"), ("both", "inner", "motor", "neither"))):
        raise ValueError("unmatched variants")
    checks = 0
    for s, variants in estimates["starts"].items():
        if len(variants) != 13:
            raise ValueError("incomplete estimates")
        for mode, metrics in variants.items():
            for field, value in metrics.items():
                total = (
                    counts[s, mode, field]
                    if field != "both"
                    else (counts[s, mode, "a"] + counts[s, mode, "b"]) / 2
                )
                if abs(total / 24 - value) > 1e-10:
                    raise ValueError((s, mode, field))
                checks += 1
    if estimates["restored_questions"] != counts["exact"]:
        raise ValueError("wrong number of restored panels")
    return {
        "runs": len(trials) * 4,
        "original_cases": counts["reference"],
        "switches": counts["tested"],
        "estimates": checks,
        "restored": counts["exact"],
    }


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for k in ("archive", "estimates", "previous"):
        p.add_argument(k, type=Path)
    args = p.parse_args()
    print(recount(read(args.archive), read(args.estimates), read(args.previous)))
