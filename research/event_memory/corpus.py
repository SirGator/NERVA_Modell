"""Read the pinned QA-SRL archives. No supplied syntax or role names enter the learner."""

import argparse
from collections import Counter
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import tarfile

from capability_lab.experiment import check, save, signature
from corroboration.evaluate import write

ARCHIVES = {
    "bank": "caba7a2d18584d6210b9a176ef6b4808d96f3d48194083dcb20db03697793e07",
    "gs": "2fdbe4274141842cdb22efc04b6330e01455e843dd1a3d6c779bd799e7110eda",
}
SIZES = {
    "train": (44482, 215432, 178160),
    "dev": (9079, 38487, 32428),
    "test": (10457, 45389, 38044),
    "gs": (999, 7097, 5849),
}


def verify(path, key):
    with path.open("rb") as f:
        check(file_digest(f, "sha256").hexdigest() == ARCHIVES[key], "different QA-SRL archive")


def source(path, split):
    name = "qasrl-gs/test.jsonl.gz" if split == "gs" else f"qasrl-v2/orig/{split}.jsonl.gz"
    with (
        tarfile.open(path, "r:") as archive,
        archive.extractfile(name) as part,
        gzip.GzipFile(fileobj=part) as stream,
    ):
        for line in stream:
            yield json.loads(line)


def majority(votes):
    counts = Counter(tuple(r["spans"][0]) for r in votes if r["isValid"] and len(r["spans"]) == 1)
    if not counts:
        return None
    (start, end), n = counts.most_common(1)[0]
    return [start, end] if n * 2 > len(votes) else None


def collect(path, split, blocked):
    inputs = []
    targets = []
    locations = []
    groups = set()
    stats = Counter()
    for row in source(path, split):
        stats["sentences"] += 1
        tokens = row["sentenceTokens"]
        group = signature([x.casefold() for x in tokens])
        groups.add(group)
        drop = group in blocked
        stats["blocked"] += drop
        for v in row["verbEntries"].values():
            pos = v["verbIndex"]
            for label in v["questionLabels"].values():
                q = label["questionString"]
                stats["questions"] += 1
                y = majority(label["answerJudgments"])
                if y is None:
                    continue
                stats["accepted"] += 1
                check(0 <= pos < len(tokens) and 0 <= y[0] < y[1] <= len(tokens), "bad location")
                if drop:
                    continue
                key = signature([split, row["sentenceId"], pos, q])
                inputs.append(dict(key=key, group=group, tokens=tokens, question=q))
                locations.append(pos)
                targets.append(y)
    check(
        tuple(stats[k] for k in ("sentences", "questions", "accepted")) == SIZES[split],
        "wrong split",
    )
    check(len({q["key"] for q in inputs}) == len(inputs), "duplicate question key")
    stats.update(kept=len(inputs), groups=len(groups - blocked))
    return inputs, locations, targets, groups, stats


def build(bank, gs, out):
    verify(bank, "bank")
    verify(gs, "gs")
    blocked = set()
    report = {}
    tests = set()
    for name in SIZES:
        x, p, y, groups, t = collect(gs if name == "gs" else bank, name, blocked)
        if name in ("train", "dev"):
            blocked.update(groups)
        elif name == "test":
            tests = groups - blocked
        else:
            t["test_overlap"] = len(tests & groups)
        print(name, dict(t), flush=True)
        digest = signature(x)
        save(out / (name + "_inputs.json.gz"), x)
        save(out / (name + "_locations.json.gz"), dict(digest=digest, positions=p))
        save(out / (name + "_targets.json.gz"), dict(digest=digest, spans=y))
        report[name] = dict(stats=t, inputs=digest, positions=signature(p), spans=signature(y))
        del x, p, y
    write(out / "corpus.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("bank", "gs", "out"):
        p.add_argument(name, type=Path)
    build(**vars(p.parse_args()))
