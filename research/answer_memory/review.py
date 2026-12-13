"""Prepare masked, fixed-order reading samples. Store judgments before joining keys."""

import argparse
from collections import Counter
import json
from pathlib import Path
from binding_reader import data
from passage_memory import corpus as source
from . import compare, corpus, sources

check = data.check


def reference(folder, group, rows):
    conf = data.read(folder / "settings.json")
    check(conf["digest"] == compare.DIGEST and conf["options"] == compare.OPTIONS, "settings")
    outputs = {}
    files = sorted((folder / group).glob("*.json"))
    for i, (row, path) in enumerate(zip(rows, files, strict=True)):
        check(path.name == f"{i:04d}.json" and row.key not in outputs, "comparison identity")
        outputs[row.key] = compare.verify(data.read(path), row)
    return outputs


def switched(key):
    return int(source.digest("11719:" + key), 16) % 2 == 1


def sample(group, raw, base, path, prior, blind, folder):
    to_read = []
    if group == "xquad":
        rows = sources.xquad(path, prior)
        others = {r.key: [t[0] for t in r.targets] for r in data.examples(path, "xquad", True)}
    else:
        check(group == "real", "unknown group")
        rows = corpus.german(raw, base, "test")
        others = reference(folder, group, rows)
    writers = data.read(blind / group / "both-11701.json")["items"]
    choices = {
        r.key: w["sentence"] for r, w in zip(rows, writers, strict=True) if r.key == w["key"]
    }
    check(len(choices) == len(rows), "record identity")
    picked = compare.select(rows, 24 if group == "xquad" else 32)
    for i, r in enumerate(picked):
        pair = [choices[r.key], others[r.key]]
        if group == "real" and switched(r.key):
            pair.reverse()
        to_read.append([i + 1, r.prompt.questions[0], r.prompt.evidence[0], *pair])
    return picked, to_read


def digest(record):
    return source.digest(json.dumps(record, ensure_ascii=False, separators=(",", ":")))


def assess(group, rows, packet, ratings):
    check(digest(packet) == ratings["packet"], "stale judgments")
    result = {"writer": Counter()}
    if group == "real":
        result["comparison"] = Counter()
    for row, mark in zip(rows, ratings["marks"], strict=True):
        check(
            len(mark) == (4 if group == "real" else 3) and set(mark) <= set("01?"),
            "unknown judgment",
        )
        if group == "real" and switched(row.key):
            mark = mark[2:] + mark[:2]
        for j, counts in enumerate(result.values()):
            f, s = mark[2 * j : 2 * j + 2]
            counts["sentence_" + f] += 1
            counts["meaning_" + s] += 1
            counts["both"] += int(f + s == "11")
            if group == "xquad":
                counts["quote_" + mark[2]] += 1
                counts["all"] += int(mark == "111")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("group", choices=("xquad", "real"))
    for name in ("raw", "base", "path", "prior", "blind", "folder", "out"):
        p.add_argument(name, type=Path)
    opt = p.parse_args()
    out = vars(opt).pop("out")
    _, packet = sample(**vars(opt))
    with out.open("x", encoding="utf-8") as f:
        for record in packet:
            print(json.dumps(record, ensure_ascii=False), file=f)
    print(digest(packet))
