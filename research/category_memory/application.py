"""Confirm public text offsets and full predictions, then evaluate free input separately."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from role_feedback.ask import parse_text
from role_feedback.corpus import fingerprint, sample
from segment_memory.ask import canonical
from segment_memory.assessment import simple, score
from segment_memory.trees import annotated, freeze
from .ask import infer

EXPECTED = {"auswahl": "chosen", "gruppen": "learned", "situation": "new"}


def predict(binary, data, base, folder, blind, temporary, out):
    corpus = "mtop" if data.is_file() else "massive"
    lines, truth, _ = sample(data, "test")
    fp = fingerprint(lines)
    check(truth is None, "test exposure")
    raw = [parse_text(q.text, corpus, key=q.key) for q in lines]
    different = [i for i, (a, b) in enumerate(zip(lines, raw, strict=True)) if a != b]
    n = len(lines)
    recent = lines + [raw[i] for i in different]
    for view, method in EXPECTED.items():
        fixed = read(
            temporary / "temporary.json.gz" if view == "situation" else blind / "answers.json.gz"
        )
        check(fixed["inputs"] == fp, "changed input")
        output, answers = infer(binary, base / "model", folder, recent, corpus, view)
        public = [canonical(q, t) for q, t in zip(recent, output, strict=True)]
        original = public[:n]
        check(answers[:n] == fixed["answers"][method], "different marking")
        if corpus == "mtop":
            check(signature(original) == signature(fixed["trees"][method]), "different tree")
        else:
            check(not different, "different words")
        current = original.copy()
        for i, t in zip(different, public[n:], strict=True):
            current[i] = t
        save(
            out / (view + ".json.gz"),
            dict(
                inputs=fp, original=original, current=current, different=different, outputs=output
            ),
        )
        print(
            "verified",
            corpus,
            view,
            n,
            len(different),
            sum(x != y for x, y in zip(original, current, strict=True)),
            flush=True,
        )


def assess(data, sealed, out):
    lines, _, truth = annotated(data, "test")
    results = {}
    for view in EXPECTED:
        doc = read(sealed / (view + ".json.gz"))
        check(doc["inputs"] == fingerprint(lines), "input drift")
        results[view] = {
            k: simple(score(lines, freeze(doc[k]), truth)) for k in ("original", "current")
        }
        print(view, results[view]["original"]["exact"], results[view]["current"]["exact"])
    write(out / "application.json", results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (predict, "binary data base folder blind temporary out"),
        (assess, "data sealed out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for name in names.split():
            cmd.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
