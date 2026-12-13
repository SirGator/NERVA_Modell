"""Cross-fit the adapted text reader and freeze its learned boundary choices."""

import argparse
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
from capability_lab.choice import call
from capability_lab.experiment import check, read, save, signature
from event_memory.network import batch, load_net, save_net
from revision_memory.extract import suggest
from revision_memory.passages import extract
from .corpus import EXAMS, questions, targets, fingerprint
from .metric import normalize


def aligned(q, y):
    # Only the written answer is available during teaching. Do not infer type from metadata.
    for gold in y:
        if len(gold) != 1 or not normalize(gold[0]):
            continue
        for match in re.finditer(re.escape(gold[0]), q["text"], re.IGNORECASE):
            starts = q["offsets"]
            i = bisect_left(starts, [match.start()])
            j = bisect_left(starts, [match.end()])
            if i < j and normalize(extract(q, (i, j))) == normalize(gold[0]):
                return i, j
    return None


def learn(binary, base, x, y):
    pairs = [(q, s) for q, g in zip(x, y, strict=True) if (s := aligned(q, g))]
    rows, spans = zip(*pairs, strict=True)
    job = dict(
        op="events",
        phase="continue_extract",
        state=base["state"],
        batch=batch(rows),
        targets=spans,
        epochs=2,
    )
    print("spans", len(rows), len(x), flush=True)
    (reply,) = call(binary, "allocate", [job])
    check(reply["state"]["outputs"] == 3 and len(reply["state"]["rows"]) == 262144, "wrong model")
    return dict(task="extract", width=262144, course=signature(job), examples=len(rows), **reply)


def write_tips(out, part, name, x, tips, model):
    check(len(tips) == len(x), "missing predictions")
    save(
        out / (part + "_" + name + ".json.gz"), dict(digest=fingerprint(x), model=model, tips=tips)
    )
    print(part, name, len(tips), flush=True)


def tips(folder, part, name, x):
    doc = read(folder / (part + "_" + name + ".json.gz"))
    check(doc["digest"] == fingerprint(x) and len(doc["tips"]) == len(x), "different questions")
    return doc["tips"]


def fold_ids(x):
    groups = sorted({q["group"] for q in x}, key=lambda g: signature([23003, g]))
    keys = {v: i % 3 for i, v in enumerate(groups)}
    return [keys[q["group"]] for q in x]


def run(binary, old, data, method, out, workers=1):
    base = load_net(old / "extract", "extract")
    check(base["task"] == "extract" and base["width"] == 262144, "expected original reader")
    x = questions(data, "train")
    if method == "original":
        for part in (*EXAMS, "train"):
            rows = x if part == "train" else questions(data, part)
            write_tips(out, part, method, rows, suggest(binary, base, rows), signature(base))
        return
    y = targets(data, x)
    if method == "adapted":
        new = learn(binary, base, x, y)
        save_net(out, "adapted", new)
        for part in EXAMS:
            rows = questions(data, part)
            write_tips(out, part, method, rows, suggest(binary, new, rows), signature(new))
        return
    group = fold_ids(x)
    result = [None] * len(x)

    def held(f):
        ii = [i for i, g in enumerate(group) if g != f]
        jj = [i for i, g in enumerate(group) if g == f]
        check(
            not {x[i]["group"] for i in ii}.intersection(x[j]["group"] for j in jj), "shared text"
        )
        new = learn(binary, base, [x[i] for i in ii], [y[i] for i in ii])
        for j, t in zip(jj, suggest(binary, new, [x[i] for i in jj]), strict=True):
            result[j] = t
        print("held", f, len(jj), flush=True)
        return dict(
            model=signature(new), lessons=new["examples"], held=len(jj), indices=signature(jj)
        )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        audit = list(pool.map(held, range(3)))
    check(all(result), "incomplete folds")
    write_tips(out, "train", "adapted", x, result, audit)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "old", "data"):
        p.add_argument(name, type=Path)
    p.add_argument("method", choices=("original", "adapted", "folds"))
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, choices=range(1, 4), default=1)
    run(**vars(p.parse_args()))
