"""Check sign-specific source replacement after sparse symbol exploration."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path

from audit import require, rows
from local import HERE, layout
from refinement_echo import f32, growth, partners, counterfactual
from refinement_explore import recording
from refinement_gain import check_layout, normalized
from refinement_order_light import audit_weights, score, LIGHT, BLOCKS
from refinement_transfer import identical, simulate

SEEDS = range(22781, 22821)
CONDITIONS = ["echo", "shift", "independent", "short"]
ARMS = CONDITIONS + ["correlation", "empty", "fixed", "random", "local-e", "local-i"]
CROSS = ["echo", "local-e", "local-i", "random"]


def histories(path, seeds):
    check_layout(path, "strong", {})
    schedule = {a: ("hidden32", 128 if a == "short" else 256) for a in CONDITIONS}
    feedback = {a: "echo" if a == "short" else a for a in CONDITIONS}
    p, samples, winners = recording(path, seeds, CONDITIONS, "events.tsv",
                                   schedule=schedule, feedback=feedback)
    for s in seeds:
        require(samples[s, "short"] == samples[s, "echo"][:128], "different early stimuli")
    history, matches = growth(path, p, samples, seeds=seeds, conditions=CONDITIONS)
    strengths = normalized(path, p, samples, history)
    plans = {}
    for a in CONDITIONS:
        complete = 0
        for s in seeds:
            count = 0
            for i, y in enumerate(p[s][4:]):
                x, _ = history[s, a, y]
                count += x == p[s][i]
                plans[s, a, y] = (x, f32(.35) if x is not None else 0.)
                if a == "echo":
                    for label in CROSS[1:]:
                        plans[s, label, y] = plans[s, a, y]
                    plans[s, "correlation", y] = x, strengths.get((s, a, y), 0.)
            complete += count == 4
        emissions = sum(schedule[a][1] - winners[s, a][None] for s in seeds)
        print(a, "emissions", emissions, "all correct", complete)
    return p, plans, matches


def check_sources(path, seeds, p):
    ports, edges = layout(path, seeds, ARMS)
    require(ports == p, "changed ports between stages")
    audit_weights(path, "echo", ports, edges, allow_silent_outputs=ARMS)
    total, changed = Counter(), Counter()
    for s, d in product(seeds, range(4)):
        eq = [edges[s, d, a] for a in CROSS]
        for local, e, i, random in zip(*eq, strict=True):
            require(local[1:] == random[1:], "unmatched slot")
            sign = local[2]
            expected = (local, random) if sign == "E" else (random, local)
            require((e, i) == expected, "cross has wrong source")
            total[sign] += 1
            changed[sign] += local != random
    # The recruitment stage precedes all four independent weight adaptations.
    seen = {}
    for r in rows(path/"partners.tsv"):
        if r["arm"] not in CROSS:
            continue
        key = r["seed"], r["swap"], r["target"]
        row = dict(r, arm="same")
        require(row == seen.setdefault(key, row), "different pretraining observations")
    print("counts", dict(total), "changed", dict(changed))


def compare(label, gains):
    wins, losses = sum(x > 0 for x in gains), sum(x < 0 for x in gains)
    total = sum(gains)
    ok = total >= 384 and wins >= 26
    print(label, total, "wins", wins, "losses", losses, "positive", ok,
          "negative", total <= -384 and losses >= 26)
    return ok


def report(path, seeds=SEEDS):
    ports, proposals, matches = histories(path, seeds)
    check_sources(path, seeds, ports)
    partners(path, ports, proposals, seeds=seeds, arms=ARMS)
    identical(path, ports, proposals, seeds, arm="echo")
    offsets = {a: 12800000 if a == "short" else 25600000 for a in ARMS}
    totals, full = score(path, seeds, ARMS, "echo", offsets=offsets)
    complete = {a: [sum(full[a, b, s] for b in LIGHT) for s in seeds] for a in ARMS+BLOCKS}
    rotated = counterfactual(path, seeds=seeds)
    print("shift counterfactual", sum(rotated.values()))
    compare("rotation", [rotated[s]-v for s, v in zip(seeds, complete["shift"], strict=True)])
    improved = {}
    for ref in ARMS[1:]+BLOCKS:
        improved[ref] = compare("echo minus "+ref, [v-w for v, w in zip(
            complete["echo"], complete[ref], strict=True)])
    contrasts = list(zip(*(complete[a] for a in CROSS), strict=True))
    compare("E", [(a-c+b-d)/2 for a, b, c, d in contrasts])
    compare("I", [(a-b+c-d)/2 for a, b, c, d in contrasts])
    compare("interaction", [a-b-c+d for a, b, c, d in contrasts])
    print("primary", matches["echo"] >= 152 and totals["echo"][0] >= 6144 and
          totals["fixed"][0] - totals["echo"][0] <= 154 and
          all(improved[a] for a in ("independent", "shift", "empty", "random")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_circuit")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        simulate(args.run, args.jobs, SEEDS, "circuit")
    report(args.run or args.report)
