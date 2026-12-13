"""Paired source-present and source-removed controls. No answer strings used to rank passages."""

import argparse
from collections import Counter
import math
from pathlib import Path
import re
import time

import pyarrow.parquet as pq
import torch

from passage_memory import corpus
from . import data, infer

DPR = {
    "train": "e8356a45e6bf41fee7007cf3f2444c7209351bf94baf71dac5f110a1117e09ff",
    "test": "f6106a22d6d6a6cab1621d70a06e0edd8edea9d1428e52424b1610f83b6228f0",
}


def normalize(s):
    return " ".join(s.casefold().split())


def dpr(folder, base, calibrate):
    fit, dev = [
        {normalize(x.prompt.question) for x in data.examples(base, kind)} for kind in ("fit", "dev")
    ]

    def load(kind):
        path = folder / (kind + ".parquet")
        data.check(data.digest(path) == DPR[kind], "wrong GermanDPR")
        return pq.read_table(
            path, columns=["question", "positive_ctxs", "hard_negative_ctxs"]
        ).to_pylist()

    test = load("test")
    eligible = dev - fit - {normalize(r["question"]) for r in test}
    panels = []
    for i, r in enumerate(load("train") if calibrate else test):
        q = r["question"]
        txt = r["hard_negative_ctxs"]["text"]
        if calibrate and (normalize(q) not in eligible or len(txt) != 3):
            continue
        (positive,) = r["positive_ctxs"]["text"]
        data.check(len(txt) == 3 and len(set([positive, *txt])) == 4, "ambiguous records")
        group = "calibrate" if calibrate else ("fit" if normalize(q) in fit else "dev")
        if not calibrate:
            data.check(normalize(q) in fit | dev, "unexpected question")
        panels.append((str(i), group, q, positive, txt))
    data.check(len(panels) == (753 if calibrate else 1025), "changed source collection")
    return panels


def words(s):
    return re.findall(r"[^\W_]+", s.casefold())


def xquad(path):
    rows = data.examples(path, "xquad")
    texts = sorted({r.prompt.context for r in rows}, key=corpus.digest)
    data.check(len(texts) == 240, "different passages")
    bags = [Counter(words(t)) for t in texts]
    frequencies = Counter(w for bag in bags for w in bag)
    lengths = [sum(v.values()) for v in bags]
    typical = sum(lengths) / len(bags)
    weights = {k: math.log1p((len(texts) - v + 0.5) / (v + 0.5)) for k, v in frequencies.items()}
    for row in rows:
        terms = sorted(set(words(row.prompt.question)))

        def value(i):
            divisor = 1.2 * (0.25 + 0.75 * lengths[i] / typical)
            return sum(
                weights[k] * 2.2 * bags[i][k] / (bags[i][k] + divisor)
                for k in terms
                if k in bags[i]
            )

        order = sorted(
            (i for i, t in enumerate(texts) if t != row.prompt.context), key=lambda i: -value(i)
        )
        yield (
            row.key,
            row.group,
            row.prompt.question,
            row.prompt.context,
            [texts[i] for i in order[:3]],
        )


def question_rows(panels, include_original):
    # The reader is presented only the text and the question. Source order
    # follows digests, independently of the role during evaluation.
    index = {}
    for _, _, q, positive, negative in panels:
        for t in [positive] + negative if include_original else negative:
            key = corpus.digest(q) + "-" + corpus.digest(t)
            index[key] = data.Case(key, "", corpus.Input(t, q))
    return [index[k] for k in sorted(index)]


def address(item):
    return item["question"] + "-" + item["digest"]


def values(panels, items):
    cache = {address(x): x["answers"]["paired"]["margin"] for x in items}
    results = []
    for key, group, q, positive, negative in panels:

        def entry(text):
            d = corpus.digest(text)
            return (cache.get(corpus.digest(q) + "-" + d), d)

        rival = max(entry(t)[0] for t in negative)
        p, d = entry(positive)
        correct = p is not None and (
            p > rival
            or (p == rival and d < min(entry(t)[1] for t in negative if entry(t)[0] == rival))
        )
        results.append(dict(key=key, group=group, positive=p, rival=rival, selected=correct))
    return results


def threshold(maxima):
    data.check(len(maxima) > 0, "no calibration")
    cutoff = sorted(maxima, reverse=True)[len(maxima) // 20]
    data.check(20 * sum(v > cutoff for v in maxima) <= len(maxima), "unsafe calibration")
    return cutoff


def evaluate(rows, cutoff):
    accepted = [r for r in rows if max(r["positive"], r["rival"]) > cutoff]
    return dict(
        n=len(rows),
        selected=sum(r["selected"] for r in rows),
        accepted=len(accepted),
        accepted_correct=sum(r["selected"] for r in accepted),
        wrong_source_only=sum(r["rival"] > cutoff for r in rows),
    )


def verify_rows(rows, items):
    data.check(len(rows) == len(items), "incomplete source decisions")
    for row, item in zip(rows, items, strict=True):
        data.check(item["key"] == row.key == address(item), "different text or question")
        v = item["answers"]["paired"]
        data.check(
            0 <= v["start"] < v["end"] <= len(row.prompt.context)
            and row.prompt.context[v["start"] : v["end"]] == v["answer"],
            "untraceable answer",
        )


def collect(base, folder, xq, model, weights, binary, out, device="cpu"):
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.40)
        torch.backends.cuda.matmul.allow_tf32 = False
    net = infer.Engine(model, weights, binary, device)
    data.check(net.paired, "paired model required")
    start = time.monotonic()
    for part in ("calibration", "dpr", "xquad"):
        panels = list(xquad(xq)) if part == "xquad" else dpr(folder, base, part == "calibration")
        rows = question_rows(panels, part == "dpr")
        target = out / part
        target.mkdir()
        print("start", part, len(panels), len(rows), flush=True)
        with (target / "currents.bin").open("xb") as file:
            items = net.predict(rows, file, 8, True)
        verify_rows(rows, items)
        data.write(target / "answers.json", items)
        if part == "calibration":
            maxima = [v["rival"] for v in values(panels, items)]
            cutoff = threshold(maxima)
            rule = dict(
                limit=cutoff,
                n=len(maxima),
                admitted=sum(x > cutoff for x in maxima),
                weights=data.digest(weights / "reader.safetensors"),
                source=data.digest(target / "answers.json"),
                binary=data.digest(binary),
            )
            data.write(out / "threshold.json", rule)
        print("finished", part, round(time.monotonic() - start, 1), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "folder", "xq", "model", "weights", "binary", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    collect(**vars(p.parse_args()))
