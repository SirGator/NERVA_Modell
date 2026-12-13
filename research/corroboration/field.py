"""Separate direct text decisions from access to external witnesses."""

import argparse
from pathlib import Path
import re
import numpy as np
from capability_lab.experiment import check, read, save, signature
from .pairs import pairs, groups, fold, votes
from .synapses import probe, learn, advantage
from .evaluate import write, summarize, read as load
from .text_model import MODEL

NEGATIVE = set("no never neither nor none not without nothing cannot nobody nowhere hardly".split())


def surface(text, hypothesis):
    def terms(s):
        return set(re.findall(r"[^\W_]+", s.casefold().replace("n't", " not")))

    a, b = terms(text), terms(hypothesis)
    check(bool(b), "no words")
    missing = min(4, 5 * len(b - a) // len(b))
    digits = set(re.findall(r"\d+", hypothesis)) <= set(re.findall(r"\d+", text))
    same = bool(a & NEGATIVE) == bool(b & NEGATIVE)
    return [[missing, 1], [5, int(digits)], [6, int(same)]]


def channel(prob):
    check(len(prob) == 3 and np.isclose(sum(prob), 1) and min(prob) >= 0, "bad probability")
    entail, neutral, against = prob
    code = 2 * min(9, int(entail * 10)) + int(against > neutral)
    return [[code, int(entail >= max(neutral, against))]]


def join(r, s):
    return r + [[20 + i, v] for i, v in s]


def training(data, train, codes):
    return [[codes[k], answer] for k in train for _, answer in data[k]]


def run(binary, root, panel, qwen, model, out):
    from .reference import validate

    inputs = pairs(root)
    raw = load(model / "probabilities.json")
    check(
        raw["encoder"] == MODEL
        and raw["inputs"] == signature([(p.text, p.hypothesis) for p in inputs]),
        "different reader",
    )
    proba = raw["outputs"]
    gold_free = votes(root)
    group = groups(inputs)
    panels = read(panel / "panel.json.gz")
    decisions = load(panel / "decisions.json")["predictions"]
    answers = {name: decisions[name] for name in ["majority", "peer", "ask"]}
    answers["qwen"] = {
        p.key: validate(load(qwen / "answers" / f"{i:04d}.json"), p) for i, p in enumerate(inputs)
    }
    reader = {p.key: channel(proba[p.key]) for p in inputs}
    answers["reader"] = {k: a[0][1] for k, a in reader.items()}
    lexical = {p.key: surface(p.text, p.hypothesis) for p in inputs}
    combined = {k: join(reader[k], lexical[k]) for k in group}
    reports = {k: combined[k] + [[27 + j, x] for j, x in gold_free[k]] for k in group}
    confidence = {"reader": {k: abs(x[0] - max(x[1:])) for k, x in proba.items()}}
    variants = dict(lexical=lexical, semantic=reader, combined=combined)
    all_codes = dict(**variants, together=reports)
    saved = []
    for f in range(5):
        old = panels[f]
        train = sorted(k for k in group if fold(group[k]) != f)
        test = sorted(set(group) - set(train))
        check(test == old["keys"], "mismatched partition")
        lessons = [
            (n, training(gold_free, train, v))
            for n, v in zip((7, 20, 27), variants.values(), strict=True)
        ]
        states = learn(binary, lessons)
        variants_w = {k: r["weights"] for k, r in zip(variants, states, strict=True)}
        check(
            variants_w["combined"] == variants_w["semantic"] + variants_w["lexical"],
            "nonlocal changes",
        )
        variants_w["together"] = variants_w["combined"] + old["fit"]["peer"]["weights"]
        queries = [(variants_w[k], [cues[i] for i in test]) for k, cues in all_codes.items()]
        result = probe(binary, queries)
        for key, row in zip(all_codes, result, strict=True):
            answers.setdefault(key, {}).update(
                {k: int(advantage(pair) > 0) for k, pair in zip(test, row["volts"], strict=True)}
            )
            confidence.setdefault(key, {}).update(
                {k: abs(advantage(pair)) for k, pair in zip(test, row["volts"], strict=True)}
            )
        saved.append(dict(keys=test, fit=states, results=result))
    write(out / "decisions.json", dict(predictions=answers, confidence=confidence))
    save(out / "contacts.json.gz", saved)
    score = summarize(
        root,
        answers,
        [
            ("combined", "reader"),
            ("semantic", "reader"),
            ("combined", "lexical"),
            ("combined", "qwen"),
            ("reader", "qwen"),
            ("together", "peer"),
            ("together", "reader"),
            ("together", "majority"),
            ("together", "ask"),
        ],
        confidence,
    )
    write(out / "field.json", score)
    print(score["paired"]["combined-reader"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "panel", "qwen", "model", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
