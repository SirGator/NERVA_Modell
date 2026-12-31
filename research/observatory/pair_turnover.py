"""Reconstruct free01's directed recurrent pairs from initialization to a fixed preview.

Only the first 10,000 rows of the fourth guarded segment enter the preview,
even after sealing. Time since the latest removal includes earlier segments.
Fractions count newly issued IDs, including multiple returns of the same pair.
A return only matches endpoints, not transmitted weights or a restored skill.
"""

import argparse
import gzip
import json
from collections import Counter
from hashlib import sha256
from itertools import islice
from pathlib import Path
from statistics import median

from sensory_model.audit_visual_graph import expected

from . import journal

WINDOW_US = 50000
PREVIEW = 10000
FIXED = 1759  # 1024 retinal, 105 motor, 315 feedback and 315 action-copy edges.


class Pairs:
    def __init__(self, initial):
        self.live = dict(initial)
        self.pairs = set(self.live.values())
        if len(self.live) != len(self.pairs):
            raise ValueError("parallel initial pairs")
        self.used = set(self.live)
        self.last = {}

    def update(self, at, growth, pruned):
        # The model validates candidates against the graph *before* pruning.
        result = []
        for edge, a, b in growth:
            pair = (a, b)
            if (
                edge in self.used
                or a == b
                or pair in self.pairs
                or not 256 <= a < 512
                or not 256 <= b < 512
            ):
                raise ValueError("duplicate or invalid directed birth")
            self.live[edge] = pair
            self.used.add(edge)
            self.pairs.add(pair)
            result.append((pair, at - self.last[pair] if pair in self.last else None))
        for edge in pruned:
            if edge not in self.live or any(item[0] == edge for item in growth):
                raise ValueError("unknown removal")
            pair = self.live.pop(edge)
            self.pairs.remove(pair)
            self.last[pair] = at
        return result

    def check(self, graph, octants):
        # Observer dumps are sampled. Check every sampled recurrent endpoint
        # and the full count of all 8 x 8 recurrent routes.
        n = sum(graph["routes"][11 * i + j][0] for i in range(1, 9) for j in range(1, 9))
        if n != len(self.live) or n + FIXED != graph["synapses"]:
            raise ValueError("recurrent inventory mismatch")
        observed = Counter((octants[src], octants[dst]) for src, dst in self.live.values())
        if any(
            observed[i, j] != graph["routes"][11 * i + j][0]
            for i in range(1, 9)
            for j in range(1, 9)
        ):
            raise ValueError("directed route mismatch")
        for edge, a, b, *_ in graph["edges"]:
            if 256 <= a < 512 and 256 <= b < 512 and self.live.get(edge) != (a, b):
                raise ValueError("sampled connection differs")


def summary(records):
    counts = Counter(p for p, _ in records)
    n = len(records)
    gaps = Counter(gap for _, gap in records if gap is not None)
    if any(t <= 0 for t in gaps):
        raise ValueError("invalid return interval")

    def fraction(x):
        return round(x / n, 6) if n else None

    result = {
        "births": n,
        "distinct_pairs": len(counts),
        "repeat_births_in_segment": n - len(counts),
        "max_for_one_pair": max(counts.values(), default=0),
        "top_ten_births": sum(v for _, v in counts.most_common(10)),
        "pairs_with_multiple_births": sum(v > 1 for v in counts.values()),
        "effective_pairs": round(n * n / sum(v * v for v in counts.values()), 4) if n else None,
        "returning": sum(gaps.values()),
        "return_fraction": fraction(sum(gaps.values())),
        "median_return_gap_seconds": median(gaps.elements()) * WINDOW_US / 1e6 if gaps else None,
    }
    for seconds in (1, 5):
        number = sum(v for t, v in gaps.items() if t * WINDOW_US <= seconds * 1000000)
        result[f"within_{seconds}s"] = number
        result[f"fraction_within_{seconds}s"] = fraction(number)
    return result


def read(path):
    if path.suffix == ".gz":
        with gzip.open(path) as stream:
            return json.load(stream)
    return json.loads(path.read_bytes())


def routes(parts, before, after, records):
    """Directed 4x4 counts, using the original shuffled membership, not cell number."""
    group = {c: h for h, part in enumerate(parts) for c in part}

    def matrix(pairs):
        counts = [[0] * len(parts) for _ in parts]
        for src, dst in pairs:
            counts[group[src]][group[dst]] += 1
        return counts

    return {
        "start": matrix(before),
        "end": matrix(after),
        "births": matrix(pair for pair, _ in records),
        "returning": matrix(pair for pair, gap in records if gap is not None),
    }


def extract(folder, meta, log, offset, parts, preview=False):
    header = read(folder / "header.json.gz")
    if header["window_us"] != WINDOW_US or header.get("offset", 0) != offset:
        raise ValueError("wrong checkpoint clock")
    if header["hemispheres"]["parts"] != parts:
        raise ValueError("hemisphere membership differs from seed")
    before = log.pairs.copy()
    octants = {cell: group for cell, group, *_ in header["cells"] if 1 <= group <= 8}
    log.check(header["initial"], octants)
    records = []
    removed = 0
    count = PREVIEW if preview else meta["observations"]
    seen = 0
    digest = sha256()
    with (folder / "journal.jsonl").open("rb") as stream:
        for i, line in enumerate(islice(stream, count)):
            digest.update(line)
            row = json.loads(line)
            at = offset + i + 1
            if (
                not line.endswith(b"\n")
                or row["i"] != i
                or row["end"] != at * WINDOW_US
                or row["start"] != row["end"] - WINDOW_US + 1
                or row["identical"] is not True
            ):
                raise ValueError("invalid row or timing")
            if row["formed"] or row["removed"] or row["structure"]:
                data = read(folder / "windows" / f"{i}.json.gz")
                if len(data["growth"]) != row["formed"] or len(data["pruned"]) != row["removed"]:
                    raise ValueError("structural count mismatch")
                records.extend(log.update(at, data["growth"], data["pruned"]))
                removed += row["removed"]
                if row["structure"]:
                    log.check(data["structure"], octants)
            if len(log.live) + FIXED != row["synapses"]:
                raise ValueError("contact imbalance")
            seen += 1
    if seen != count or (
        not preview
        and (
            digest.hexdigest() != meta["journal_sha256"]
            or meta["native"]["offset"] != offset + count
        )
    ):
        raise ValueError("insufficient or altered rows")
    return {
        "hemispheres": routes(parts, before, log.pairs, records),
        "prefix_sha256": digest.hexdigest(),
        "windows": count,
        "end_offset": offset + count,
        "core_contacts": len(log.live),
        "removed": removed,
        **summary(records),
    }


def report(root, *, through=None):
    """Default to the fixed preview. A later horizon requires all corresponding seals."""
    if through is not None and through < 4:
        raise ValueError("use a sealed continuation from segment 4 onwards")
    root = root.resolve()
    guarded = root / "guarded"
    previous = None
    offset = 0
    out = {"sealed": {}, "window_us": WINDOW_US}
    for path in ("start", "round1", "long/segment-0001", "carried", *range(1, (through or 4) + 1)):
        folder = guarded / f"segment-{path:04d}" if isinstance(path, int) else root / path
        preview = path == 4 and through is None
        if through is not None and isinstance(path, int):
            seal = read(guarded / f"{folder.name}-summary.json")
            if seal["offset"] != read(folder / "meta.json")["native"]["offset"]:
                raise ValueError("unmatched seal")
        meta = read(folder / "meta.json") if preview else journal.validated(folder)
        if previous is None:
            conf = meta["config"]
            layout = conf["hemispheres"]
            if (
                conf["cells"] != 256
                or conf["resolution"] != 16
                or conf["rgb"]
                or conf["fanout"] != 4
                or conf["coding"] != "poisson"
                or not conf["distributed"]
                or layout != {"sizes": [64] * 4, "bridges": 1, "tissue": {"Clusters": 4}}
            ):
                raise ValueError("unexpected initial wiring")
            parts, graph = expected(conf["seed"], ([64] * 4, 1, {"Clusters": 4}), 256)
            log = Pairs(
                {
                    1024 + 4 * (src - 256) + i: (src, dst)
                    for src, targets in graph.items()
                    for i, dst in enumerate(targets)
                }
            )
        else:
            if (
                meta["parent"] != str(previous)
                or meta["parent_hash"] != journal.fingerprint(previous / "meta.json")
                or meta["config"] != conf
                or bool(meta.get("new_environment")) != (path == 1)
            ):
                raise ValueError("different model history")
            if path == 1:
                journal.validate_transfer(meta, read(previous / "meta.json"))
        result = extract(folder, meta, log, offset, parts, preview)
        if isinstance(path, int) and path >= 2 and not preview:
            out["sealed"][str(path)] = result
        elif preview:
            out["preview_segment_4"] = result
        offset = result["end_offset"]
        previous = folder
    # This invariant is checked at creation, then at every birth and removal.
    # A parallel pair aborts the audit even if it would disappear later.
    out["parallel_pairs_observed"] = len(log.live) - len(log.pairs)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    output = Path("target/pair-turnover/report.json")
    data = report(args.root)
    output.parent.mkdir(exist_ok=True, parents=True)
    journal.store(output, data)
    print(json.dumps(data))
