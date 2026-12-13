"""Audit sentence locations and abstentions on the original, frozen held-out scores."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

import numpy as np
import torch

from . import assess, corpus as c, evidence, integreat, train


def lines(text, start, end):
    c.check(0 <= start < end <= len(text), "span outside its passage")
    return text.count("\n", 0, start), text.count("\n", 0, end - 1)


def credited(bounds, targets):
    first, last = bounds
    c.check(0 <= first <= last, "invalid line numbers")
    return all(i in targets for i in range(first, last + 1))


def errors(choices, targets, scores):
    kept = np.array(scores) >= 0
    supported = np.array([bool(t) for t in targets])
    located = np.array([credited(b, t) for b, t in zip(choices, targets, strict=True)])
    c.check(kept.shape == supported.shape, "missing scores")
    found = kept & located
    silent = ~kept & ~supported
    correct = found | silent
    result = dict(outputs=int(kept.sum()), marked=int(found.sum()),
                  correct_abstention=int(silent.sum()), missed=int((~kept & supported).sum()),
                  unmarked=int((kept & supported & ~located).sum()),
                  unsupported=int((kept & ~supported).sum()),
                  multiline=sum(int(k and a != b) for k,(a,b) in zip(kept,choices,strict=True)),
                  accuracy=float(correct.mean()),
                  output_marked=float(found.sum()/kept.sum()) if kept.any() else None)
    return result, correct.astype(int)


def interval(groups, delta):
    values = defaultdict(list)
    for key, d in zip(groups, delta, strict=True):
        values[key].append(d)
    clusters = [values[key] for key in sorted(values)]
    sums = np.array([sum(sample) for sample in clusters])
    sizes = np.array([len(sample) for sample in clusters])
    draws = np.random.default_rng(5235).integers(len(clusters), size=(2000, len(clusters)))
    simulated = sums[draws].sum(1)/sizes[draws].sum(1)
    return dict(groups=len(clusters), difference=float(delta.mean()),
                percentile95=np.percentile(simulated, [2.5, 97.5]).tolist())


def evaluate(binary, weights, cache, source, archived, out):
    torch.set_num_threads(2)
    c.verify(source, integreat.DIGEST)
    prompts = [(r["id"], c.Input(r["context"], r["question"]))
               for r in json.loads(source.read_bytes()) if r["language"] == "de"]
    net, lex = train.restore(weights)
    contexts, signals = assess.currents(net, lex, cache, [p for _,p in prompts])
    picks = assess.decisions(binary, signals, contexts, "full")
    bounds = [lines(p.context, s["start"], s["end"])
              for (_,p),s in zip(prompts,picks,strict=True)]
    saved = json.loads((archived/"measurements.json").read_bytes())
    ids = [i for i,_ in prompts]
    c.check(saved["identity"] == ids and len(ids) == 666, "changed questions")
    for inp,pick in zip(saved["inputs"],picks,strict=True):
        c.check(inp["activation"] == [pick["strength"], math.log1p(pick["margin"])],
                "changed activation")
    report = json.loads((archived/"report.json").read_bytes())
    scores = dict(always=[1.] * len(prompts),
                  margin=[p["margin"] - report["threshold"] for p in picks])
    for part in evidence.PARTS:
        scores[part] = json.loads((archived/f"{part}-held.json").read_bytes())
    assess.write(out/"positions.json", dict(identity=ids, bounds=bounds, scores=scores))

    c.verify(source, integreat.DIGEST)
    rows = [r for r in json.loads(source.read_bytes()) if r["language"] == "de"]
    c.check(integreat.grouped(rows) == saved["fold"], "changed groups")
    for r in rows:
        c.check(all(0 <= i <= r["context"].count("\n") for i in r["answers"]), "invalid gold")
    targets = [set(r["answers"]) for r in rows]
    results, correct = {}, {}
    for label, values in scores.items():
        c.check(evidence.quality([bool(t) for t in targets], values) == report["results"][label],
                "binary results changed")
        results[label], correct[label] = errors(bounds, targets, values)
        print(label, results[label], flush=True)
    gain = interval(integreat.group_ids(rows), correct["combined"] - correct["always"])
    assess.write(out/"report.json", dict(results=results, combined_minus_always=gain))
    print(gain)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("binary", "weights", "cache", "source", "archived", "out"):
        parser.add_argument(k, type=Path)
    args = parser.parse_args()
    evaluate(**vars(args))
