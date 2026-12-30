"""Recount structural change from exchanged edges alone and retention from raw spikes."""

import random
from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import mean

from .audit_confirmation import fires
from .trials import read


def specificity(raw):
    # Only exchanged edges contribute to the difference. Compare by explicit view/letter loops.
    probes = [dict(p) for p in raw["probes"][0][12:24]]
    opportunities = sum(cell >= 240 for q in probes for cell in q) * 6 * 2
    delta = 0
    used = set()
    for block in raw["exchanges"]:
        for decision in block["decisions"]:
            sources = decision["sources"]
            for pos, edge in enumerate(decision["slots"]):
                if edge in used or edge % 12 >= 6:
                    raise ValueError("contact used twice or wrong type")
                used.add(edge)
                before, after = sources[pos], sources[pos ^ decision["choice"]]
                target = edge // 12
                for i, spikes in enumerate(probes):
                    if target not in spikes:
                        continue
                    for j, other in enumerate(probes):
                        if i // 4 == j // 4:
                            continue
                        earlier = before in other and abs(other[before] - spikes[target]) <= 200
                        later = after in other and abs(other[after] - spikes[target]) <= 200
                        delta += (int(later) - int(earlier)) * (3 if i % 4 == j % 4 else -1)
    return delta / (opportunities * 3), len(used) // 4


def kept(seed, order, worlds):
    ports = list(range(4))
    random.Random(f"ports/{seed}").shuffle(ports)
    cases = 0
    start = 0 if order == "ab" else 2
    matched = ((0, 1), (2, 3)) if not start else ((0, 2), (1, 3))
    for view in range(3):
        for left, right in matched:
            for j in (0, 1):
                q = 12 + 4 * view + start + j
                cases += all(
                    fires(worlds[w]["response"]["series"][stage]["responses"][q])
                    == ports[start + side]
                    for w, side in ((left, j), (right, 1 - j))
                    for stage in (1, 2)
                )
    return cases / 12


def audit(index, estimates):
    starts = set()
    counts = Counter()
    for file in read(index)["files"]:
        path = index.with_name(file["file"])
        if sha256(path.read_bytes()).hexdigest() != file["sha256"]:
            raise ValueError("different panel")
        for sample in read(path):
            seed = sample["seed"]
            if seed in starts:
                raise ValueError("duplicate panel")
            starts.add(seed)
            values = defaultdict(dict)
            for trial in sample["trials"]:
                key, order = trial["description"]["name"].rsplit("-", 1)
                raw = trial["records"]
                structural, n = specificity(raw["inner"])
                counts["quartets"] += n
                if order in values[key]:
                    raise ValueError("duplicate order")
                values[key][order] = {
                    "specific": structural,
                    "kept": kept(seed, order, raw["worlds"]),
                }
            targets = estimates["starts"][str(seed)]
            if values.keys() != targets.keys():
                raise ValueError("variant mismatch")
            for key, point in targets.items():
                for field in ("specific", "kept"):
                    value = mean(values[key][order][field] for order in ("ab", "ba"))
                    if abs(value - point[field]) > 1e-10:
                        raise ValueError((seed, key, field))
                    counts[field] += 1
    if starts != set(range(29600, 29632)):
        raise ValueError("different starts")
    return dict(counts)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("index", type=Path)
    p.add_argument("estimates", type=Path)
    a = p.parse_args()
    print(audit(a.index, read(a.estimates)))
