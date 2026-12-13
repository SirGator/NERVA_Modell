"""Replay the released index on all test inputs, with and without MTOP word boundaries."""

import argparse
from pathlib import Path
from unicodedata import normalize

from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from role_feedback.ask import parse_text
from role_feedback.corpus import fingerprint
from .corpus import LANGUAGES, sample
from .index import infer


def spans(q, marks):
    """Compare half-open character ranges in NFC, even with different tokenizations."""

    def offset(pos):
        return len(normalize("NFC", q.text[:pos]))

    return sorted({(offset(q.offsets[a][0]), offset(q.offsets[b - 1][1]), r) for a, b, r in marks})


def identify(q, row, labels):
    i, marks = row
    return (labels[i] if i is not None else None), spans(q, marks)


def run(binary, data, model, old, selected, policy, out):
    info = load(policy / "policy.json")
    config = load(model / "selection.json")
    check(config["policy"] == signature(info) and config["method"] == info["choice"], "policy")
    output = {}
    for stage, source, key in (("before", old, "original"), ("after", selected, info["choice"])):
        batch = read(source / "answers.json.gz")
        check(signature(batch) == info["records"][key], "answers changed")
        for lang in LANGUAGES:
            qs, _ = sample(data, lang, "test")
            texts = [parse_text(q.text, key=q.key) for q in qs]
            saved = batch["parts"][lang + "_test"]
            rows, _ = infer(binary, model, qs, stage)
            check(
                fingerprint(qs) == saved["inputs"] and signature(rows) == signature(saved["rows"]),
                "index drift",
            )
            raw, docs = infer(binary, model, texts, stage)
            for q, row, doc in zip(texts, raw, docs, strict=True):
                arguments = doc["arguments"]
                check(
                    all(a["text"] == q.text[a["start"] : a["end"]] for a in arguments),
                    "text offsets",
                )
                ranges = sorted((a["start"], a["end"], a["role"]) for a in arguments)
                check((doc["intent"], ranges) == identify(q, row, batch["names"]), "presentation")
            output[lang + "_" + stage] = dict(
                names=batch["names"],
                inputs=fingerprint(qs),
                raw=fingerprint(texts),
                rows=rows,
                automatic=raw,
            )
            print(lang, stage, len(rows), flush=True)
    save(out / "app.json.gz", output)


def evaluate(data, out):
    saved = read(out / "app.json.gz")
    report = {}
    for lang in LANGUAGES:
        qs, truth = sample(data, lang, "test", True)
        texts = [parse_text(q.text, key=q.key) for q in qs]
        for stage in ("before", "after"):
            key = lang + "_" + stage
            src = saved[key]
            check(
                src["inputs"] == fingerprint(qs) and src["raw"] == fingerprint(texts), "utterances"
            )
            counts = dict(
                n=len(qs), different_words=0, changed=0, official=0, automatic=0, lost=0, won=0
            )
            for q, r, a, b in zip(qs, texts, src["rows"], src["automatic"], strict=True):
                i, s = truth[q.key]
                target = i, spans(q, s)
                left = identify(q, a, src["names"])
                right = identify(r, b, src["names"])
                counts["different_words"] += q.terms != r.terms
                counts["changed"] += left != right
                counts["official"] += left == target
                counts["automatic"] += right == target
                counts["lost"] += left == target and right != target
                counts["won"] += left != target and right == target
            print(key, counts)
            report[key] = counts
    write(out / "app.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, params in ((run, "binary data model old selected policy out"), (evaluate, "data out")):
        s = sub.add_parser(fn.__name__)
        s.set_defaults(fn=fn)
        for k in params.split():
            s.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
