"""Strict source validation. Strip worker identifiers and withhold answer fields."""

from collections import defaultdict
import csv
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
from capability_lab.experiment import check

FILES = {
    "rte.standardized.tsv": "3187c5de59b9b9c596d490d25b5f5f108090a35cbdd10e81f21e6d1939d6ba79",
    "rte1.tsv": "f59dfe1ceac428c63b463b4b6df41341e22e07faac8602aa83c5e7298908a80f",
}


@dataclass(frozen=True)
class Pair:
    key: str
    text: str
    hypothesis: str


def table(root: Path, file: str):
    path = root / file
    check(hashlib.sha256(path.read_bytes()).hexdigest() == FILES[file], "input changed")
    with path.open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src, delimiter="\t", quoting=csv.QUOTE_NONE))


def pairs(root):
    out = [Pair(r["id"], r["text"], r["hypothesis"]) for r in table(root, "rte1.tsv")]
    check(
        len(out) == len({p.key for p in out}) == 800 and all(p.text and p.hypothesis for p in out),
        "pair count",
    )
    return out


def votes(root):
    rows = table(root, "rte.standardized.tsv")
    names = sorted({x["!amt_worker_ids"] for x in rows})
    check(len(names) == 164 and len(rows) == 8000, "vote count")
    by = {name: i for i, name in enumerate(names)}
    out = defaultdict(list)
    for r in rows:
        bit = int(r["response"])
        check(bit in (0, 1), "nonbinary response")
        out[r["orig_id"]].append([by[r["!amt_worker_ids"]], bit])
    check(
        len(out) == 800 and all(len(v) == len({i for i, _ in v}) == 10 for v in out.values()),
        "not ten sources",
    )
    return {k: sorted(v) for k, v in out.items()}


def gold(root):
    out = {x["id"]: int(x["value"] == "TRUE") for x in table(root, "rte1.tsv")}
    check(
        all(out[x["orig_id"]] == int(x["gold"]) for x in table(root, "rte.standardized.tsv")),
        "inconsistent targets",
    )
    return out


def fold(tag):
    return int(hashlib.sha256(("nerva-12411:" + tag).encode()).hexdigest(), 16) % 5


def groups(rows):
    parent = {r.key: r.key for r in rows}

    def representative(k):
        while parent[k] != k:
            k = parent[k]
        return k

    first = {}
    for r in rows:
        for text in (r.text, r.hypothesis):
            normalized = re.sub(r"[\W_]+", "", text.casefold())
            check(normalized, "empty after normalization")
            link = first.setdefault(normalized, r.key)
            a, b = representative(link), representative(r.key)
            parent[max(a, b)] = min(a, b)
    return {k: representative(k) for k in parent}
