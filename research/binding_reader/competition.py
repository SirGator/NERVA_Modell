"""Source competition on externally selected passages, with a second calibrated decision."""

import argparse
from collections import Counter, defaultdict
from heapq import nsmallest
import math
from pathlib import Path
import time
import torch

from passage_memory import corpus
from . import data, infer, panels
from .data import check, read, write


def tasks(rows):
    texts = sorted({r.prompt.context for r in rows}, key=corpus.digest)
    check(len(texts) >= 4, "not enough passages")
    postings = defaultdict(list)
    lengths = []
    for i, text in enumerate(texts):
        bag = Counter(panels.words(text))
        lengths.append(sum(bag.values()))
        for term, freq in bag.items():
            postings[term].append((i, freq))
    typical = sum(lengths) / len(lengths)
    divisor = [1.2 * (0.25 + 0.75 * n / typical) for n in lengths]
    idx = {t: i for i, t in enumerate(texts)}
    for r in rows:
        scores = [0.0] * len(texts)
        for k in sorted(set(panels.words(r.prompt.question))):
            matches = postings.get(k, ())
            weight = math.log1p((len(texts) - len(matches) + 0.5) / (len(matches) + 0.5))
            for i, freq in matches:
                scores[i] += weight * 2.2 * freq / (freq + divisor[i])
        scores[idx[r.prompt.context]] = -math.inf
        take = nsmallest(3, range(len(texts)), key=lambda i: -scores[i])
        yield (r.key, r.group, r.prompt.question, r.prompt.context, [texts[i] for i in take])


def decisions(items):
    result = {panels.address(x): x["answers"]["paired"] for x in items}
    check(len(result) == len(items), "duplicate question and passage")
    return result


def ranked(cache, question, texts):
    def item(t):
        digest = corpus.digest(t)
        x = cache[corpus.digest(question) + "-" + digest]
        return x["margin"], digest

    return sorted(map(item, texts), key=lambda x: (-x[0], x[1]))


def calibration(base, folder, saved):
    jobs = panels.dpr(folder, base, True)
    items = read(saved / "calibration/answers.json")
    panels.verify_rows(panels.question_rows(jobs, False), items)
    cache = decisions(items)
    rankings = [ranked(cache, q, neg) for _, _, q, _, neg in jobs]
    levels = [r[0][0] for r in rankings]
    gaps = [r[0][0] - r[1][0] for r in rankings]
    rule = read(saved / "threshold.json")
    check(
        rule["limit"] == panels.threshold(levels)
        and rule["source"] == data.digest(saved / "calibration/answers.json"),
        "calibration changed",
    )
    cutoff = panels.threshold(gaps)
    return dict(
        level=rule["limit"],
        gap=cutoff,
        admitted=sum(g > cutoff for g in gaps),
        n=len(gaps),
        weights=rule["weights"],
        binary=rule["binary"],
        source=rule["source"],
    )


def collect(base, folder, saved, path, model, weights, binary, out, device="cpu"):
    start = time.monotonic()
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.40)
        torch.backends.cuda.matmul.allow_tf32 = False
    rule = calibration(base, folder, saved)
    check(
        rule["weights"] == data.digest(weights / "reader.safetensors")
        and rule["binary"] == data.digest(binary),
        "provenance",
    )
    write(out / "thresholds.json", rule)
    print("locked", rule, flush=True)
    jobs = list(tasks(data.examples(path, "mlqa")))
    rows = panels.question_rows(jobs, False)
    print("start", len(jobs), len(rows), flush=True)
    net = infer.Engine(model, weights, binary, device)
    check(net.paired, "expected coupled readout")
    with (out / "currents.bin").open("xb") as file:
        items = net.predict(rows, file, 8, True)
    panels.verify_rows(rows, items)
    write(out / "answers.json", items)
    print("finished", round(time.monotonic() - start, 1), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "folder", "saved", "path", "model", "weights", "binary", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    collect(**vars(p.parse_args()))
