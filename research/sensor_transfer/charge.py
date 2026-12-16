"""Independent first-hop counterfactual on matched, undamped initial currents."""

import argparse
import math
import struct
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from ndm_scale.contacts import MASK, choose, half
from ndm_scale.metrics import classify, write

from .study import HERE, SEEDS, check, lab

ONE = 1 << 29
N = 16384
OFFSETS = (
    (0, 0),
    (1, 0),
    (-1, 0),
    (0, 1),
    (0, -1),
    (1, 1),
    (-1, -1),
    (1, -1),
    (-1, 1),
    (2, 0),
    (-2, 0),
    (0, 2),
    (0, -2),
    (2, 1),
    (-2, -1),
    (1, -2),
)


def draws(seed):
    while True:
        seed = (seed + 0x9E3779B97F4A7C15) & MASK
        x = ((seed ^ (seed >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK
        yield x ^ (x >> 31)


def assignment(seed):
    draw = draws(seed)
    signs = []
    for _ in range(240):
        next(draw)
        signs.append(-1 if (next(draw) >> 40) / 16777216 < 0.2 else 1)
    draw = draws(seed ^ 0x7F01CCAB)
    perm = list(range(240))
    for sign in (1, -1):
        ids = [i for i, v in enumerate(signs) if v == sign]
        shuffled = ids.copy()
        for i, s in enumerate(ids):
            j = i + next(draw) % (len(ids) - i)
            shuffled[i], shuffled[j] = shuffled[j], shuffled[i]
            perm[s] = shuffled[i]
    return signs, perm


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


@lru_cache(maxsize=512)
def weight(square):
    q = f32(f32(math.sqrt(square)) / 2.5)
    y = f32(q * q)
    w = f32(f32(0.024) + f32(f32(0.37) / f32(1 + f32(y * y))))
    check((w * ONE).is_integer(), "non-integral current")
    return int(w * ONE)


def distance(a, b):
    return (a % 16 - b % 16) ** 2 + (a // 16 % 16 - b // 16 % 16) ** 2


def initial(seed):
    rows = {}
    donors = [[] for _ in range(240)]
    posts = {}
    for post, source, copy in choose(seed, N):
        rows[post] = source
        if copy or 242 <= post < 256:
            continue
        if post >= 256 and min(source) >= 242 and post % 256 < 240:
            posts.setdefault(post % 256, post)
        for k, s in enumerate(source):
            if s < 240:
                donors[s].append((-weight(distance(s, post)), post, k))
    for choices in donors:
        choices.sort()
    slots = {
        p: sorted(range(64), key=lambda k: -weight(distance(p, rows[p][k])))[:16]
        for p in posts.values()
    }
    links = [[] for _ in range(240)]
    for rank, (dx, dy) in enumerate(OFFSETS):
        for center in range(240):
            s = (center % 16 + dx) % 16 + 16 * ((center // 16 + dy) % 15)
            post = posts[center]
            k = slots[post][rank]
            displaced = rows[post][k]
            j = next(
                j
                for j, (_, d, _) in enumerate(donors[s])
                if d != displaced and displaced not in rows[d]
            )
            neg, d, di = donors[s].pop(j)
            check(rows[d][di] == s, "donor mismatch")
            rows[d][di] = displaced
            rows[post][k] = s
            links[s].append((post, k, -neg))
    return rows, links


def layout_hash(rows):
    h = 0xCBF29CE484222325
    for post, row in rows.items():
        for pre in row:
            h = half(half(h, pre), post) if 249 <= post < 256 else half(half(h, post), pre)
    return h


def controls(seed):
    rows, links = initial(seed)
    signs, perm = assignment(seed)
    result = []
    for mapping in (range(240), perm):
        outputs = [[] for _ in range(240)]
        for source, moved in enumerate(mapping):
            check(signs[source] == signs[moved], "polarity")
            for rank, (post, k, _) in enumerate(links[source]):
                rows[post][k] = moved
                outputs[moved].append((post, signs[moved] * links[moved][rank][2]))
        result.append((outputs, layout_hash(rows)))
    return result


def code(outputs, active):
    currents = {}
    excitatory = inhibitory = 0
    for s in active:
        for post, w in outputs[s]:
            currents[post] = currents.get(post, 0) + w
            excitatory += max(0, w)
            inhibitory += min(0, w)
    return {p for p, x in currents.items() if x >= ONE}, (excitatory, inhibitory)


def run(folder):
    table = []
    for stage, starts in SEEDS.items():
        raw = lab.load(folder / (stage + ".json.gz"))["records"]
        last = None
        for seed, family in starts:
            if last != seed:
                fields = controls(seed)
                last = seed
            local, mixed = [
                raw[f"{seed}-{family}-carry-1{tag}"]["data"] for tag in ("", "-shuffled")
            ]
            for d, (outputs, h) in zip((local, mixed), fields):
                check(h == d["layout_hash"], "different graph")
                mass = sum(abs(w) for row in outputs for _, w in row)
                check(mass == d["geometry"]["selected_mass"] * ONE, "different initial mass")
            for offset, kind in ((0, "tiles"), (14, "scattered")):
                codes = [[], []]
                doses = []
                for i in range(offset, offset + 14):
                    active = local["probes"][i]["primary"]
                    check(set(active) == set(mixed["probes"][i]["primary"]), "inputs")
                    replies = [code(q, active) for q, _ in fields]
                    check(replies[0][1] == replies[1][1], "unmatched current")
                    doses.append(replies[0][1])
                    for j in (0, 1):
                        codes[j].append(replies[j][0])
                for i in range(7):
                    a, b = [classify(x[i + 7], x[:7], i)[2] for x in codes]
                    table.append(
                        {
                            "stage": stage,
                            "seed": seed,
                            "family": family,
                            "stimulus": kind,
                            "channel": i,
                            "full_positive": doses[i][0],
                            "full_negative": doses[i][1],
                            "partial_positive": doses[i + 7][0],
                            "partial_negative": doses[i + 7][1],
                            "local": a,
                            "mixed": b,
                        }
                    )
    return table


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--folder", type=Path, default=HERE / "results")
    p.add_argument("--save", action="store_true")
    args = p.parse_args()
    rows = run(args.folder)
    if args.save:
        write(args.folder, "charge.csv", rows)
    with TemporaryDirectory() as tmp:
        write(Path(tmp), "charge.csv", rows)
        check(
            (Path(tmp) / "charge.csv").read_bytes() == (args.folder / "charge.csv").read_bytes(),
            "different charge analysis",
        )
    for stage in SEEDS:
        for stimulus in ("tiles", "scattered"):
            matches = [r for r in rows if r["stage"] == stage and r["stimulus"] == stimulus]
            print(
                stage,
                stimulus,
                len(matches),
                "local",
                sum(r["local"] for r in matches),
                "mixed",
                sum(r["mixed"] for r in matches),
            )
