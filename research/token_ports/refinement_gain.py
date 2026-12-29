"""Independent check of firing opportunities, source choice and gain on the same histories."""
import argparse
from itertools import product
from pathlib import Path
from statistics import correlation, median
import subprocess

from audit import require, rows
from local import HERE, MODEL, collect, pack, resources
from refinement_explore import recording, parse, growth, f32

SEEDS = range(22681, 22701)
GRAPHS = ("original", "strong", "visual")
MODES = ("visual8", "visual2", "hidden32", "hidden8")
ARMS = [f"{mode}-{n}" for mode, n in product(MODES, (32, 128))]


def run(root, jobs):
    subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                   cwd=MODEL, check=True)
    for graph in GRAPHS:
        folder = root / graph
        extra = ["ports.tsv", "strength.tsv"]
        collect(folder, SEEDS, lambda s: [
            "--four", "--local", "refinement", "variety", "explore", "gain", str(s), graph,
            *(str((folder/str(s)/t).resolve()) for t in extra)], jobs, compact=True)
        for t in extra:
            pack(folder, SEEDS, t, True)


def check_layout(folder, graph, inputs):
    for r in rows(folder/"ports.tsv"):
        s = int(r["seed"])
        ins, outs = parse(r["inputs"]), parse(r["outputs"])
        require(inputs.setdefault(s, ins) == ins, "different input ports")
        hidden = set(parse(r["core"])) - set(ins+outs)
        supported = set()
        for contact in filter(bool, r["support"].split(",")):
            x, y, w, retina = contact.split(":")
            require(int(x) in hidden and int(y) in outs and retina in {"0", "1"}
                    and 0 <= f32(w) <= 2., "not an internal contact")
            if f32(w) >= .25 and (graph != "visual" or int(retina)):
                supported.add(int(y))
        require(graph == "original" or set(outs) == supported, "missing strong support")


def normalized(folder, p, series, links):
    result = {}
    for r in rows(folder/"strength.tsv"):
        k = s, a, dst = int(r["seed"]), r["arm"], int(r["target"])
        x = int(r["source"])
        require(k not in result and links[k][0] == x, "source changed with scale")
        j = p[s][4:].index(dst)
        source = [v.get(x, 0.) for _, v in series[s, a]]
        target = [y[j] for y, _ in series[s, a]]
        value = f32(f32(.35) * max(0., correlation(source, target)))
        require(abs(f32(r["normalized"])-value) <= 1e-7, "incorrect correlation strength")
        result[k] = f32(r["normalized"])
    require(set(result) == {k for k, (x, _) in links.items() if x is not None}, "missing weights")
    return result


def report(root):
    schedule = {f"{m}-{n}": (m, n) for m, n in product(MODES, (32, 128))}
    candidate, inputs, improvement = {}, {}, {}
    for graph in GRAPHS:
        folder = root / graph
        check_layout(folder, graph, inputs)
        p, series, won = recording(folder, SEEDS, ARMS, schedule=schedule)
        for s, m in product(SEEDS, MODES):
            require(series[s, f"{m}-32"] == series[s, f"{m}-128"][:32], "unmatched prefix")
        links, _ = growth(folder, p, series, seeds=SEEDS, conditions=ARMS, file="edges.tsv")
        strengths = normalized(folder, p, series, links)
        print("anatomy arm outputs covered complete correct wrong missing slope corr fixed false-slope false-corr false-fixed median-slope median-corr")
        for a in ARMS:
            m, n = schedule[a]
            emissions = sum(n-won[s, a][None] for s in SEEDS)
            covered = sum(all(won[s, a][i] for i in range(4)) for s in SEEDS)
            complete, wrong, miss = 0, 0, 0
            slope, corr, false_slope, false_corr = [], [], 0, 0
            for s in SEEDS:
                hit = 0
                for wanted, y in zip(p[s][:4], p[s][4:]):
                    k = s, a, y
                    x, w = links[k]
                    if x is None:
                        miss += 1
                    elif x == wanted:
                        hit += 1
                        slope.append(w)
                        corr.append(strengths[k])
                    else:
                        wrong += 1
                        false_slope += w >= .25
                        false_corr += strengths[k] >= .25
                complete += hit == 4
            sc, sr = (sum(w >= .25 for w in values) for values in (slope, corr))
            print(graph, a, emissions, covered, complete, len(corr), wrong, miss,
                  sc, sr, len(corr), false_slope, false_corr, wrong,
                  *(round(median(v), 4) if v else None for v in [slope, corr]))
            candidate[graph, a] = (complete, sr, len(corr), -false_corr,
                                    -n, -GRAPHS.index(graph), -MODES.index(m))
            improvement[graph, a] = sr-sc >= 16 and false_corr-false_slope <= 2
        resources(folder, SEEDS)
    best = max(candidate, key=candidate.get)
    c, _, n = candidate[best][:3]
    print("choice", best, "coverage", c >= 16 and n >= 76, "strength", improvement[best])
    return best


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_gain")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        run(args.run, args.jobs)
    report(args.run or args.report)
