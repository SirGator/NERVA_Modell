"""Reconstruct local pairing from exploratory spikes and the feedback that followed them."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from math import isclose, isfinite, sqrt
from pathlib import Path
from statistics import fmean
import subprocess

from audit import require, rows
from four import CYCLE, read_trace, winner
from local import HERE, MODEL, collect, layout, pack
from refinement_order_light import audit_weights, score, LIGHT, BLOCKS
from refinement_partner import f32

SEEDS = range(22621, 22661)
CONDITIONS = ["echo", "shift", "independent", "silent"]
ARMS = CONDITIONS + ["rest", "empty", "fixed", "random"]
EXTRA = ["events.tsv", "growth.tsv", "partners.tsv"]


def run(folder, jobs):
    subprocess.run(["cargo", "build", "--release", "--locked", "--example", "token_binding"],
                   cwd=MODEL, check=True)
    collect(folder, SEEDS, lambda s: [
        "--four", "--local", "refinement", "variety", "echo", str(s),
        *(str((folder/str(s)/t).resolve()) for t in EXTRA)], jobs, compact=True)
    for name in EXTRA:
        pack(folder, SEEDS, name, True)


def index(s):
    return int(s) if s != "-" else None


def streams(path):
    events = iter(rows(path / "events.tsv"))
    traces = {}
    differences = Counter()
    for s, a in product(SEEDS, CONDITIONS):
        stream = []
        for k in range(32):
            r = next(events)
            pulse = CYCLE[k % len(CYCLE)]
            require((s, a, k, pulse, (k+1)*100000) == (
                    int(r["seed"]), r["arm"], int(r["index"]), int(r["pulse"]), int(r["end_us"])),
                    "wrong exploration schedule")
            y = tuple(map(f32, r["y"].split(",")))
            require(len(y) == 4 and all(isfinite(v) and v >= 0 for v in y), "invalid motor trace")
            j = winner(y) if max(y) > 0 else None
            expected = None
            if j is not None:
                expected = {"echo": j, "shift": (j+1) % 4, "silent": None,
                            "independent": CYCLE[(k+1) % 16]}[a]
            require(index(r["emitted"]) == j and index(r["returned"]) == expected,
                    "feedback did not follow observed activity")
            differences[a] += j != pulse
            x = {}
            for pair in filter(bool, r["x"].split(",")):
                i, value = pair.split(":")
                require(int(i) not in x and isfinite(f32(value)) and f32(value) > 0, "source trace")
                x[int(i)] = f32(value)
            stream.append((y, x))
        traces[s, a] = stream
    require(next(events, None) is None, "extra feedback events")
    print("different from injection", dict(differences))
    return traces


def projected(x, y):
    mx, my = fmean(x), fmean(y)
    q = fmean((v-mx)**2 for v in x) + f32(.01)
    cov = fmean((u-mx)*(v-my) for u, v in zip(x, y))
    return cov/sqrt(q), f32(max(0., min(f32(.35), cov/q)))


def growth(path, ports, signals, *, seeds=SEEDS, conditions=CONDITIONS, file="growth.tsv"):
    learned, pools, ranges = {}, {}, []
    matches, rotated, counts = Counter(), Counter(), Counter()
    for r in rows(path / file):
        key = s, a, j = int(r["seed"]), r["arm"], int(r["target"])
        i = ports[s][4:].index(j)
        ids = list(map(int, r["eligible"].split(",")))
        pool = set(ids)
        require(key not in learned and len(pool) == len(ids) and j not in pool and
                pool.issuperset(ports[s][:4]) and pools.setdefault((s, j), pool) == pool,
                "changed growth eligibility or pre-existing token direction")
        ranges.append(len(pool))
        stream = signals[s, a]
        y = [z[i] for z, _ in stream]
        options = {}
        # A source that never spiked cannot have positive centered evidence.
        for src in pool.intersection(set().union(*(set(x) for _, x in stream))):
            score, weight = projected([x.get(src, 0.) for _, x in stream], y)
            if score > f32(1e-6):
                options[src] = score, weight
        chosen = min(options, key=lambda x: (-options[x][0], x), default=None)
        score, weight = options.get(chosen, (0., 0.))
        require(index(r["chosen"]) == chosen and f32(r["weight"]) == weight and
                isclose(float(r["score"]), score, rel_tol=1e-10, abs_tol=1e-12),
                f"incorrect delayed growth {key}")
        learned[key] = chosen, weight
        matches[a] += chosen == ports[s][i]
        rotated[a] += chosen == ports[s][(i+1) % 4]
        counts[a] += chosen is not None
    require(set(learned) == {(s, a, j) for s, a in product(seeds, conditions) for j in ports[s][4:]},
            "missing proposal")
    print("eligible range", min(ranges), max(ranges))
    for a in conditions:
        print(a, "formed", counts[a], "matching", matches[a], "rotated", rotated[a])
    return learned, matches


def partners(path, ports, proposals, *, seeds=SEEDS, arms=ARMS):
    who, matched, rotated, copied, silent = {}, Counter(), Counter(), Counter(), Counter()
    for r in rows(path / "partners.tsv"):
        key = s, d, a, dst = int(r["seed"]), int(r["swap"]), r["arm"], int(r["target"])
        i = ports[s][4:].index(dst)
        if a == "fixed":
            source, w = ports[s][i], f32(.35)
        elif a == "empty":
            source, w = None, 0.
        else:
            source, w = proposals[s, a if (s, a, dst) in proposals else "echo", dst]
        require(key not in who and index(r["source"]) == source and 0 <= f32(r["weight"]) <= w,
                "changed growth assignment")
        choices = {}
        for c in filter(bool, r["candidates"].split(",")):
            x, score, cov = c.split(":")
            require(int(x) not in choices and int(x) != dst and
                    isfinite(float(score)) and isfinite(float(cov)), "invalid connected source")
            choices[int(x)] = float(cov) if float(score) > f32(1e-6) else None
        new = set(ports[s][:4]).intersection(choices)
        require(new == ({source} if source in ports[s][:4] else set()), "hidden token connection")
        if source is not None:
            require(source in choices, "proposal was not inserted")
        valid = [x for x in choices if choices[x] is not None]
        selected = min(valid, key=lambda x: (-choices[x], x), default=None)
        require(selected == index(r["partner"]), "incorrect visual comparison")
        matched[a] += selected == ports[s][i]
        rotated[a] += selected == ports[s][(i+1) % 4]
        copied[a] += selected is not None and selected == source
        silent[a] += selected is None
        who[key] = selected
    require(set(who) == {(s, d, a, j) for s, d, a in product(seeds, range(4), arms)
                         for j in ports[s][4:]}, "missing comparison")
    for a in arms:
        print(a, "partner matches", matched[a], "rotated", rotated[a],
              "new contact selected", copied[a], "own", silent[a])


def counterfactual(path, *, seeds=SEEDS):
    counts = Counter()
    for r in rows(path / "results.tsv"):
        if r["arm"] == "shift":
            target = (int(r["class"]) + int(r["swap"]) - 1) % 4
            i = int(r["index"])
            counts[int(r["seed"]), int(r["light"]), i] += (
                winner(read_trace(r, "out")) == target and int(r[f"spikes{target}"]) > 0)
    return {s: sum(counts[s, b, i] == 4 for b, i in product(LIGHT, range(48))) for s in seeds}


def check_fixed(path, ports, proposals):
    # For equal new contacts the two conditions start from the exact same
    # state. Compare every subsequent response as well as the final counts.
    graphs = {s for s in SEEDS if all(
        proposals[s, "echo", y] == (x, f32(.35)) for x, y in zip(ports[s][:4], ports[s][4:]))}
    print("identical to prescribed", len(graphs))
    for file in ("edges.tsv", "partners.tsv", "results.tsv"):
        pending = []
        last = None
        for r in rows(path/file):
            if int(r["seed"]) not in graphs:
                continue
            key = r["seed"], r["swap"]
            if last != key:
                require(not pending, "unpaired controls")
                last = key
            if r["arm"] == "echo":
                pending.append(dict(r, arm="fixed"))
            elif r["arm"] == "fixed":
                require(pending and pending.pop(0) == r, "unequal control after equal formation")
        require(not pending, "incomplete prescribed control")


def report(path):
    ports, edges = layout(path, SEEDS, ARMS)
    audit_weights(path, "echo", ports, edges, allow_silent_outputs=ARMS)
    for s, d in product(SEEDS, range(4)):
        ref, random = edges[s, d, "echo"], edges[s, d, "random"]
        require(ref != random and [(j, p) for i, j, p in ref] == [(j, p) for i, j, p in random],
                "unmatched random")
    proposals, matches = growth(path, ports, streams(path))
    partners(path, ports, proposals)
    check_fixed(path, ports, proposals)
    offsets = {a: 0 if a == "rest" else 3200000 for a in ARMS}
    totals, full = score(path, SEEDS, ARMS, "echo", offsets=offsets)
    complete = {(s, a): sum(full[a, b, s] for b in LIGHT)
                for s, a in product(SEEDS, [*ARMS, *BLOCKS])}
    rotated = counterfactual(path)
    print("shift counterfactual", sum(rotated.values()))

    def compare(other, correction=False):
        delta = [(rotated[s] if correction else complete[s, "echo"]) - complete[s, other] for s in SEEDS]
        wins = sum(d > 0 for d in delta)
        ok = sum(delta) >= 384 and wins >= 26
        print("rotated" if correction else "echo", "minus", other, sum(delta), "wins", wins,
              "ties", delta.count(0), "contrast", ok)
        return ok

    improved = {a: compare(a) for a in [*ARMS[1:], *BLOCKS]}
    print("rotation", compare("shift", True))
    print("primary", matches["echo"] >= 152 and totals["echo"][0] >= 6144 and
          totals["fixed"][0] - totals["echo"][0] <= 154 and
          all(improved[a] for a in ("independent", "shift", "silent", "empty", "random")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--report", type=Path, default=HERE / "refinement_echo")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.run:
        run(args.run, args.jobs)
    report(args.run or args.report)
