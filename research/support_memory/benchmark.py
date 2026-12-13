"""Paired decisions with common prompts, fixed review samples and a label sensitivity check."""

import argparse
from pathlib import Path
from capability_lab.experiment import read, signature, check
from corroboration.evaluate import write, read as load
from event_memory.audit import paired
from revision_memory.reference import DIGEST, OPTIONS, verify, prompt
from revision_memory.course import digest
from revision_memory.passages import extract
from .challenge import examples, challenge
from .reference import open_sample
from .corpus import inputs, labels
from .assessment import summary, points, marks
from .release import top, score


def external(directory, sample, render):
    settings = load(directory / "settings.json")
    check(
        settings["items"] == signature(sample)
        and settings["digest"] == DIGEST
        and settings["options"] == OPTIONS,
        "reference setup changed",
    )
    result = [verify(v, load(directory / f"{i:04d}.json"), render) for i, v in enumerate(sample)]
    check(result == load(directory / "qwen.json"), "reference answers changed")
    return result


def compare(sample, rows, y, answers):
    vals = [r["margin"] for r in rows]
    check(
        all(v == score(r["volts"]) for v, r in zip(vals, rows, strict=True)),
        "wrong channel difference",
    )
    local = [extract(q, r["span"]) for q, r in zip(sample, rows, strict=True)]
    variants = {"nerva": (local, [v > 0 for v in vals])}
    for name, pred in answers.items():
        mask = [s != "NO_ANSWER" for s in pred]
        variants[name] = (pred, mask)
        variants["equal_" + name] = (local, top(vals, sum(mask)))
    result = {}
    for policy in ("any", "majority"):
        pos = [r["present"] if policy == "any" else r["yes"] * 2 > r["votes"] for r in y]
        data = {}
        scored = {}
        for name, (pred, mask) in variants.items():
            pts = [v if p else (0, 0.0) for v, p in zip(points(pred, y), pos, strict=True)]
            stats = summary(pts, pos, mask)
            stats["truncated"] = pred.count("[TRUNCATED]")
            stats["nonliteral"] = sum(
                ok and a not in q["text"] for ok, a, q in zip(mask, pred, sample, strict=True)
            )
            data[name] = stats
            scored[name] = [bool(t) for t in marks(pts, pos, mask)]
        contrast = {k: paired(scored["nerva"], scored[k]) for k in answers}
        result[policy] = dict(positive=sum(pos), stats=data, paired=contrast)
    return result


def run(data, work, raw, first, plain, demos, out):
    x = inputs(None, data, "reviews")
    joint = read(work / "joint/reviews_joint.json.gz")
    check(digest(x) == joint["digest"], "wrong reader")
    index = {v["key"]: i for i, v in enumerate(x)}
    before = open_sample(data)
    other = challenge(data)
    check(len({q["group"] for q in before + other}) == 240, "sample overlap")
    old = {"plain": external(first, before, prompt)}
    fresh = {
        "plain": external(plain, other, prompt),
        "examples": external(demos, other, examples(data)),
    }
    y = labels(None, data, "reviews", x, raw)
    result = {}
    for name, sample, candidates in (("initial", before, old), ("new", other, fresh)):
        subset = [index[q["key"]] for q in sample]
        result[name] = compare(
            sample, [joint["rows"][i] for i in subset], [y[i] for i in subset], candidates
        )
        print(name, result[name]["any"]["stats"], flush=True)
    write(out / "benchmark.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "work", "raw", "first", "plain", "demos", "out"):
        p.add_argument(key, type=Path)
    run(**vars(p.parse_args()))
