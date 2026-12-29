"""Compare grouping and nominal step per visual pair after local symbol exploration."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path

from audit import require, rows
from local import HERE, layout
from four import read_trace, winner
from refinement_echo import f32, growth, partners
from refinement_explore import recording
from refinement_gain import check_layout, normalized
from refinement_order_light import audit_weights, score, LIGHT
from refinement_transfer import simulate

SEEDS = range(22821, 22861)
ARMS = ["echo", "w32-20", "w64-40", "w16-5", "w32-10", "w64-10", "w64-20"]


def verify(path, seeds, arms):
    check_layout(path, "strong", {})
    p, samples, winners = recording(path, seeds, ["echo"], "events.tsv",
                                   schedule={"echo": ("hidden32", 256)})
    learned, _ = growth(path, p, samples, seeds=seeds, conditions=["echo"])
    normalized(path, p, samples, learned)
    plans = {k: (x, f32(.35) if x is not None else 0.) for k,(x,_) in learned.items()}
    partners(path, p, plans, seeds=seeds, arms=arms)
    emissions = sum(256 - winners[s, "echo"][None] for s in seeds)
    print("echoes", emissions, "fully matched", sum(all(plans[s,"echo",y][0] == x
          for x,y in zip(p[s][:4], p[s][4:], strict=True)) for s in seeds))
    ports, edges = layout(path, seeds, arms)
    require(ports == p, "changed ports after exploration")
    for s, d, arm in product(seeds, range(4), arms):
        require(edges[s,d,arm] == edges[s,d,arms[0]], "different visual contacts")
    # Earlier experiments allowed decay of a token link during the acquisition.
    # Require exactly the same pre-practice state at the recorded sites here.
    seen = {}
    for r in rows(path/"partners.tsv"):
        key = r["seed"], r["swap"], r["target"]
        row = dict(r, arm="same")
        require(row == seen.setdefault(key,row), "different calibration before weight learning")
    audit_weights(path, arms[0], ports, edges, allow_silent_outputs=arms)


def compare(full, a, b, seeds=SEEDS):
    gains = [sum(full[a,x,s]-full[b,x,s] for x in LIGHT) for s in seeds]
    mid = sum(full[a,x,s]-full[b,x,s] for x,s in product((190,235), seeds))
    wins = sum(d>0 for d in gains)
    losses = sum(d<0 for d in gains)
    advantage = sum(gains)>=384 and wins>=26 and mid>=-76
    disadvantage = sum(gains)<=-384 and losses>=26 and mid<=76
    print(a, "minus", b, "total", sum(gains), "wins", wins, "losses", losses,
          "middle", mid, "advantage", advantage, "disadvantage", disadvantage)
    return advantage, disadvantage


def intervention(path, seeds):
    """Match the exact test position before counting transitions under a lesion."""
    table = Counter()
    pending = {}
    for r in rows(path/"results.tsv"):
        if r["arm"] not in ("echo", "block-i"):
            continue
        key = tuple(int(r[q]) for q in ("seed","swap","index","light"))
        target = (int(r["class"]) + key[1]) % 4
        fired = [int(r[f"spikes{j}"]) > 0 for j in range(4)]
        if not fired[target]:
            status = "silent"
        elif winner(read_trace(r, "out")) != target:
            status = "loses"
        else:
            status = "ok"
        if r["arm"] == "echo":
            require(key not in pending, "duplicate position")
            pending[key] = status
        else:
            table[pending.pop(key),status] += 1
    require(not pending and table.total() == len(seeds)*4*48*4, "unpaired block-i")
    print("intact, block-i", sorted(table.items()))
    return table


def report(path):
    verify(path, SEEDS, ARMS)
    totals, full = score(path, SEEDS, ARMS, "echo", offsets=dict.fromkeys(ARMS, 25600000))
    table = intervention(path, SEEDS)
    for i,arm in enumerate(("echo","block-i")):
        require(totals[arm][1] == sum(n for k,n in table.items() if k[i]=="ok"), "answer mismatch")
    compare(full, "w64-40", "echo")
    compare(full, "w64-20", "w16-5")
    compare(full, "w64-10", "echo")
    compare(full, "echo", "block-e")
    compare(full, "echo", "block-i")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=6)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--run", type=Path)
    group.add_argument("--report", type=Path, default=HERE/"refinement_grouping")
    args = parser.parse_args()
    if args.run:
        simulate(args.run.resolve(),args.jobs,SEEDS,"grouping")
    report(args.run or args.report)
