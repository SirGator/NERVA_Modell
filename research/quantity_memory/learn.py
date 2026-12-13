"""Train the native path ranker from the set of paths matching the answer."""

import argparse
from collections import Counter
import gzip
from hashlib import file_digest
import json
from multiprocessing import get_context
from pathlib import Path
import random
import shutil
import subprocess
from capability_lab.experiment import check, signature, dump
from corroboration.evaluate import write, read
from event_memory.network import save_net
from .candidates import Context, WIDTH
from .corpus import questions, targets, fingerprint
from .metric import valid, normalize
from .spans import tips


def match(args):
    q, a, b, gold = args
    case, options = Context(q, a, b).build()
    solutions = valid(gold)
    good = [i for i, (text, _) in enumerate(options) if normalize(text) in solutions]
    kinds = sorted({case["paths"][i][0] for i in good})
    n = len(case["paths"])
    return (dump(case) if good else None), good, kinds, n


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def encode(data, original, folds, out, workers):
    x = questions(data, "train")
    y = targets(data, x)
    a = tips(folds, "train", "adapted", x)
    b = tips(original, "train", "original", x)
    rows = zip(x, a, b, y, strict=True)
    file = out / "lessons.gz"
    labels = []
    seen = Counter()
    n = 0
    with (
        get_context("fork").Pool(workers) as pool,
        gzip.GzipFile(filename=str(file), mode="xb", mtime=0, compresslevel=1) as stream,
    ):
        for i, (line, good, kinds, length) in enumerate(pool.imap(match, rows, chunksize=48)):
            n += length
            if line is None:
                seen["unreachable"] += 1
                continue
            seen["multiple_paths"] += len(good) > 1
            seen["multiple_ops"] += len(kinds) > 1
            seen["text_and_numeric"] += kinds[0] < 2 <= kinds[-1]
            seen["text"] += kinds[0] < 2
            seen["numeric"] += kinds[-1] >= 2
            seen["max_matches"] = max(seen["max_matches"], len(good))
            if labels:
                stream.write(b",")
            stream.write(line)
            labels.append(good)
            if (i + 1) % 5000 == 0:
                print(i + 1, len(labels), flush=True)
    meta = dict(
        examples=len(x),
        lessons=len(labels),
        counts=dict(seen),
        paths=n,
        ids=fingerprint(x),
        inputs=digest(file),
        readers=signature([a, b]),
        labels=signature(labels),
    )
    write(out / "labels.json", labels)
    write(out / "teaching.json", meta)
    print(meta, flush=True)


def train(binary, course, mode, out):
    meta = read(course / "teaching.json")
    labels = read(course / "labels.json")
    cases = course / "lessons.gz"
    check(meta["inputs"] == digest(cases) and meta["labels"] == signature(labels), "lesson change")
    check(mode in ("fixed", "latent"), "unknown teaching rule")
    order = list(range(len(labels)))
    rng = random.Random(23009)
    rounds = []
    for _ in range(4):
        rng.shuffle(order)
        rounds.append(order.copy())
    settings = dict(
        op="quantity", phase="train", width=WIDTH, rounds=rounds, fixed=mode == "fixed", good=labels
    )
    # Stream one request into the learner, without materialising all paths in Python.
    with subprocess.Popen(
        [binary, "allocate"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as process:
        with process.stdin as target, gzip.open(cases, "rb") as source:
            target.write(dump(settings)[:-1] + b',"cases":[')
            shutil.copyfileobj(source, target, length=1 << 20)
            target.write(b"]}\n")
        line = process.stdout.read()
        check(process.wait() == 0, "training process failed")
    reply = json.loads(line)
    check(reply["state"]["outputs"] == 9 and len(reply["state"]["rows"]) == WIDTH, "model shape")
    print(mode, reply["stats"], flush=True)
    save_net(out, mode, dict(task=mode, width=WIDTH, course=signature([meta, settings]), **reply))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, args in [(encode, "data original folds out"), (train, "binary course mode out")]:
        s = sub.add_parser(fn.__name__)
        s.set_defaults(run=fn)
        for k in args.split():
            s.add_argument(k, type=str if k == "mode" else Path)
        if fn == encode:
            s.add_argument("--workers", type=int, choices=range(1, 9), default=2)
    a = vars(p.parse_args())
    a.pop("run")(**a)
