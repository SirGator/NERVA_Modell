"""Text-only view, separate teaching and assessment views for MASSIVE de-DE."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from unicodedata import normalize

from capability_lab.experiment import check

SPLITS = {
    "train": ("train", 11514, "49ae57c8c2ee50f5d14df0fbbb275b3c2429ba71ec0e823ee975d40ed6c6bbdc"),
    "validation": ("dev", 2033, "42797d430834f891c85413b8b421bcbd852d9ccbb082f203b33ac821c3a7c583"),
    "test": ("test", 2974, "3f15d6dcac758a56b4528a06b002252846208ebb8101f6159bc16ed836c55982"),
}


@dataclass(frozen=True)
class Utterance:
    key: str
    text: str

    @property
    def group(self):
        return " ".join(words(self.text))


def words(text):
    return re.findall(r"[^\W_]+", normalize("NFC", text).casefold())


def partition(folder: Path, name, labels=False):
    import pyarrow.parquet as pq

    tag, n, digest = SPLITS[name]
    f = folder / (name + ".parquet")
    check(sha256(f.read_bytes()).hexdigest() == digest, "MASSIVE changed")
    columns = ["id", "utt", "locale", "partition"] + (["intent"] if labels else [])
    t = pq.read_table(f, columns=columns)
    info = json.loads(t.schema.metadata[b"huggingface"])["info"]["features"]
    names = info["intent"]["names"]
    check(
        len(t) == n
        and len(set(names)) == len(names) == 60
        and set(t["locale"].to_pylist()) == {"de-DE"}
        and set(t["partition"].to_pylist()) == {tag},
        "bad partition",
    )
    items = [
        Utterance(k, x) for k, x in zip(t["id"].to_pylist(), t["utt"].to_pylist(), strict=True)
    ]
    check(
        len({q.key for q in items}) == n and all(q.text.strip() and q.group for q in items),
        "empty or duplicate",
    )
    gold = (
        dict(zip((q.key for q in items), t["intent"].to_pylist(), strict=True)) if labels else None
    )
    if gold is not None:
        check(set(gold.values()) <= set(range(60)), "bad class")
    return items, names, gold


def strict(root, part="test"):
    check(part in ("validation", "test"), "unsupported split")
    items, names, _ = partition(root, part)
    seen = set()
    ids = set()
    for before in ["train", "validation"] if part == "test" else ["train"]:
        training, lookup, _ = partition(root, before)
        check(lookup == names, "labels reordered")
        seen.update(r.group for r in training)
        ids.update(r.key for r in training)
    check(not ids.intersection(r.key for r in items), "overlapping identifiers")
    eligible = []
    for r in items:
        if r.group not in seen:
            eligible.append(r)
            seen.add(r.group)
    return eligible


def draw(k, prefix):
    return sha256((str(prefix) + ":" + k).encode()).hexdigest()


def sample(root):
    chosen = sorted(strict(root), key=lambda q: draw(q.key, 12810))[:512]
    check(len(chosen) == 512, "insufficient examples")
    return chosen


def examples(root):
    training, names, y = partition(root, "train", True)
    result = []
    for j in range(len(names)):
        candidates = [q for q in training if y[q.key] == j]
        compact = [r for r in candidates if len(r.text) <= 80]
        picked = (
            min(compact, key=lambda r: draw(r.key, 12811))
            if compact
            else min(candidates, key=lambda r: len(r.text))
        )
        result.append(picked.text)
    return names, result
