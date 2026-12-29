"""Does unlabelled exploration help later visual token responses?"""
import argparse
from itertools import product
from pathlib import Path
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, layout, pack
from refinement_echo import f32, growth, partners, counterfactual
from refinement_explore import recording
from refinement_gain import check_layout, normalized
from refinement_order_light import audit_weights, score, LIGHT, BLOCKS

SEEDS = range(22701, 22741)
CONDITIONS = ["echo", "shift", "independent", "sparse"]
ARMS = CONDITIONS + ["slope", "constant", "empty", "fixed", "random", "sparse-slope",
                     "sparse-constant"]
EXTRA = ["events.tsv", "growth.tsv", "strength.tsv", "ports.tsv", "partners.tsv"]


def run(folder, jobs):
    subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                   cwd=MODEL, check=True)
    collect(folder, SEEDS, lambda s: [
        "--four", "--local", "refinement", "variety", "explore", "transfer", str(s),
        *(str((folder/str(s)/t).resolve()) for t in EXTRA)], jobs, compact=True)
    for name in EXTRA:
        pack(folder, SEEDS, name, True)


def histories(path):
    check_layout(path, "strong", {})
    schedule = {a: ("hidden32" if a == "sparse" else "hidden8", 128) for a in CONDITIONS}
    feedback = {a: "echo" if a == "sparse" else a for a in CONDITIONS}
    p, samples, winners = recording(path, SEEDS, CONDITIONS, "events.tsv",
                                   schedule=schedule, feedback=feedback)
    history, matches = growth(path, p, samples, seeds=SEEDS, conditions=CONDITIONS)
    strengths = normalized(path, p, samples, history)
    plans = {}
    for a in ARMS:
        if a in ("empty", "fixed"):
            continue
        base = a if a in CONDITIONS else ("sparse" if a.startswith("sparse-") else "echo")
        strong = wrong = correct = complete = 0
        for s in SEEDS:
            n = 0
            for i, y in enumerate(p[s][4:]):
                key = s, base, y
                x, slope = history[key]
                if x is None:
                    weight = 0.
                elif a.endswith("slope"):
                    weight = slope
                elif a.endswith("constant"):
                    weight = f32(.35)
                else:
                    weight = strengths[key]
                n += x == p[s][i]
                strong += x == p[s][i] and weight >= .25
                wrong += x != p[s][i] and weight >= .25
                plans[s, a, y] = x, weight
            correct += n
            complete += n == 4
        emissions = sum(128 - winners[s, base][None] for s in SEEDS)
        print(a, "emissions", emissions, "complete", complete, "correct", correct,
              "strong", strong, "strong errors", wrong)
    return p, plans, matches


def identical(path, p, plans):
    # Same state and all four chosen contacts as the prescribed network.
    equal = {s for s in SEEDS if all(plans[s, "constant", y] == (x, f32(.35))
                                    for x, y in zip(p[s][:4], p[s][4:]))}
    print("constant should match prescribed on", len(equal), "graphs")
    for file in ("edges.tsv", "partners.tsv", "results.tsv"):
        pending = []
        last = None
        for r in rows(path/file):
            if int(r["seed"]) not in equal:
                continue
            key = r["seed"], r["swap"]
            if last != key:
                require(not pending, "unpaired controls")
                last = key
            if r["arm"] in ("constant", "check-constant"):
                pending.append(dict(r, arm=r["arm"].replace("constant", "fixed")))
            if r["arm"] in ("fixed", "check-fixed"):
                require(pending and pending.pop(0) == r, "control diverged on identical contacts")
        require(not pending, "incomplete prescribed control")


def report(path):
    p, plans, matches = histories(path)
    ports, edges = layout(path, SEEDS, ARMS)
    require(ports == p, "port layout changed since exploration")
    audit_weights(path, "echo", ports, edges, allow_silent_outputs=ARMS)
    for s, d in product(SEEDS, range(4)):
        ref, random = edges[s, d, "echo"], edges[s, d, "random"]
        require(ref != random and [(j, p) for i, j, p in ref] == [(j, p) for i, j, p in random],
                "unmatched random")
    partners(path, ports, plans, seeds=SEEDS, arms=ARMS)
    identical(path, p, plans)
    totals, full = score(path, SEEDS, ARMS, "echo", offsets=dict.fromkeys(ARMS, 12800000))
    complete = {(s, a): sum(full[a, b, s] for b in LIGHT)
                for s, a in product(SEEDS, [*ARMS, *BLOCKS])}
    rotated = counterfactual(path, seeds=SEEDS)
    print("shift counterfactual", sum(rotated.values()))

    def compare(first, other):
        delta = [(rotated[s] if first == "rotated" else complete[s, first])
                 - complete[s, other] for s in SEEDS]
        wins = sum(d > 0 for d in delta)
        ok = sum(delta) >= 384 and wins >= 26
        print(first, "minus", other, sum(delta), "wins", wins, "ties", delta.count(0),
              "contrast", ok)
        return ok

    improved = {a: compare("echo", a) for a in [*ARMS[1:], *BLOCKS]}
    print("rotation", compare("rotated", "shift"))
    for name in ("sparse-slope", "sparse-constant"):
        compare("sparse", name)
    print("primary", matches["echo"] >= 152 and totals["echo"][0] >= 6144 and
          totals["fixed"][0] - totals["echo"][0] <= 154 and
          all(improved[a] for a in ("independent", "shift", "empty", "random")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_transfer")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        run(args.run, args.jobs)
    report(args.run or args.report)
