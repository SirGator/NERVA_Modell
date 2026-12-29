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

def settings(density):
    alternate = "dense" if density else "sparse"
    conditions = ["echo", "shift", "independent", alternate]
    controls = ["slope", "constant", "empty", "fixed", "random"]
    extra = (["dense-constant", "dense-links", "sparse-links"] if density
             else ["sparse-slope", "sparse-constant"])
    seeds = range(22741, 22781) if density else range(22701, 22741)
    return seeds, conditions, conditions + controls + extra


EXTRA = ["events.tsv", "growth.tsv", "strength.tsv", "ports.tsv", "partners.tsv"]


def run(folder, jobs, *, density=False):
    seeds, _, _ = settings(density)
    simulate(folder, jobs, seeds, "density" if density else "transfer")


def simulate(folder, jobs, seeds, design):
    subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                   cwd=MODEL, check=True)
    collect(folder, seeds, lambda s: [
        "--four", "--local", "refinement", "variety", "explore", design, str(s),
        *(str((folder/str(s)/t).resolve()) for t in EXTRA)], jobs, compact=True)
    for name in EXTRA:
        pack(folder, seeds, name, True)


def histories(path, seeds, conditions, arms, density):
    check_layout(path, "strong", {})
    alt = conditions[-1]
    schedule = {a: ("hidden32" if (a == alt) != density else "hidden8", 128) for a in conditions}
    feedback = {a: "echo" if a == alt else a for a in conditions}
    p, samples, winners = recording(path, seeds, conditions, "events.tsv",
                                   schedule=schedule, feedback=feedback)
    history, matches = growth(path, p, samples, seeds=seeds, conditions=conditions)
    strengths = normalized(path, p, samples, history)
    plans = {}
    for a in arms:
        if a in ("empty", "fixed"):
            continue
        base = a if a in conditions else (alt if a.startswith(alt+"-") else "echo")
        strong = wrong = correct = complete = 0
        for s in seeds:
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
        emissions = sum(128 - winners[s, base][None] for s in seeds)
        print(a, "emissions", emissions, "complete", complete, "correct", correct,
              "strong", strong, "strong errors", wrong)
    return p, plans, matches


def identical(path, p, plans, seeds, arm="constant"):
    # Same state and all four chosen contacts as the prescribed network.
    equal = {s for s in seeds if all(plans[s, arm, y] == (x, f32(.35))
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
            if r["arm"] in (arm, "check-"+arm):
                pending.append(dict(r, arm=r["arm"].replace(arm, "fixed")))
            if r["arm"] in ("fixed", "check-fixed"):
                require(pending and pending.pop(0) == r, "control diverged on identical contacts")
        require(not pending, "incomplete prescribed control")


def report(path, *, density=False):
    seeds, conditions, arms = settings(density)
    p, plans, matches = histories(path, seeds, conditions, arms, density)
    ports, edges = layout(path, seeds, arms)
    require(ports == p, "port layout changed since exploration")
    audit_weights(path, "echo", ports, edges, allow_silent_outputs=arms)
    for s, d in product(seeds, range(4)):
        ref, random = edges[s, d, "echo"], edges[s, d, "random"]
        require(ref != random and [(j, p) for i, j, p in ref] == [(j, p) for i, j, p in random],
                "unmatched random")
    partners(path, ports, plans, seeds=seeds, arms=arms)
    identical(path, p, plans, seeds)
    totals, full = score(path, seeds, arms, "echo", offsets=dict.fromkeys(arms, 12800000))
    complete = {(s, a): sum(full[a, b, s] for b in LIGHT)
                for s, a in product(seeds, [*arms, *BLOCKS])}
    rotated = counterfactual(path, seeds=seeds)
    print("shift counterfactual", sum(rotated.values()))

    def compare(first, other):
        delta = [(rotated[s] if first == "rotated" else complete[s, first])
                 - complete[s, other] for s in seeds]
        wins = sum(d > 0 for d in delta)
        ok = sum(delta) >= 384 and wins >= 26
        print(first, "minus", other, sum(delta), "wins", wins, "ties", delta.count(0),
              "contrast", ok)
        return ok

    improved = {a: compare("echo", a) for a in [*arms[1:], *BLOCKS]}
    print("rotation", compare("rotated", "shift"))
    if density:
        compare("dense", "dense-constant")
        split(complete, seeds)
    else:
        for name in ("sparse-slope", "sparse-constant"):
            compare("sparse", name)
    print("primary", matches["echo"] >= 152 and totals["echo"][0] >= 6144 and
          totals["fixed"][0] - totals["echo"][0] <= 154 and
          all(improved[a] for a in ("independent", "shift", "empty", "random")))


def split(complete, seeds):
    values = {"contacts": [], "state": [], "interaction": []}
    for s in seeds:
        aa, ab, ba, bb = [complete[s, a] for a in ("echo", "dense-links", "sparse-links", "dense")]
        links = (aa-ab+ba-bb)/2
        state = (aa-ba+ab-bb)/2
        require(links+state == aa-bb, "density decomposition")
        values["contacts"].append(links)
        values["state"].append(state)
        values["interaction"].append(aa-ab-ba+bb)
    for k, changes in values.items():
        wins = sum(d > 0 for d in changes)
        print(k, sum(changes), "wins", wins, "ties", changes.count(0),
              "contrast", sum(changes) >= 384 and wins >= 26)
    return values


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--density", action="store_true")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    default = HERE / ("refinement_density" if args.density else "refinement_transfer")
    if args.run:
        run(args.run, args.jobs, density=args.density)
    report(args.run or args.report or default, density=args.density)
