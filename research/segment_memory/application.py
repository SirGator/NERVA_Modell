"""Check the indexed application against sealed outputs, then grade raw input separately."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import write
from role_feedback.ask import parse_text
from role_feedback.corpus import fingerprint, sample
from role_feedback.assessment import paired
from .ask import infer, canonical
from .trees import annotated, freeze
from .assessment import score, simple


def predict(binary, data, model, blind, out, bound=None):
    corpus = "mtop" if data.is_file() else "massive"
    lines, truth, _ = sample(data, "test")
    fp = fingerprint(lines)
    check(truth is None and (bound is not None) == (corpus == "mtop"), "wrong test route")
    raw = [parse_text(q.text, corpus, key=q.key) for q in lines]
    check(all(q.text == r.text for q, r in zip(lines, raw, strict=True)), "text normalization")
    different = [i for i, (q, r) in enumerate(zip(lines, raw, strict=True)) if q != r]
    recent = lines + [raw[i] for i in different]
    output, answers = infer(binary, model, recent, corpus)
    public = [canonical(q, t) for q, t in zip(recent, output, strict=True)]
    original = public[: len(lines)]
    records = read(blind / "answers.json.gz")
    check(
        records["inputs"] == fp and records["rows"]["chosen"] == answers[: len(lines)],
        "different markings",
    )
    if bound is not None:
        learned = read(bound / "bound.json.gz")
        check(
            learned["inputs"] == fp
            and signature(original) == signature(learned["answers"]["chosen"]),
            "different trees",
        )
    current = original.copy()
    for i, t in zip(different, public[len(lines) :], strict=True):
        current[i] = t
    save(
        out / "application.json.gz",
        dict(inputs=fp, original=original, current=current, different=different, outputs=output),
    )
    print(
        "verified",
        len(lines),
        "tokenization",
        len(different),
        "changed outputs",
        sum(x != y for x, y in zip(original, current, strict=True)),
    )


def assess(data, sealed, out):
    lines, _, truth = annotated(data, "test")
    results = read(sealed / "application.json.gz")
    check(results["inputs"] == fingerprint(lines), "changed inputs")
    previous = score(lines, freeze(results["original"]), truth)
    current = score(lines, freeze(results["current"]), truth)
    report = dict(
        token_changes=len(results["different"]),
        original=simple(previous),
        current=simple(current),
        paired=paired(current, previous, [q.group for q in lines]),
    )
    write(out / "application.json", report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for name, fn, args in [
        ("predict", predict, "binary data model blind out"),
        ("assess", assess, "data sealed out"),
    ]:
        cmd = sub.add_parser(name)
        cmd.set_defaults(fn=fn)
        for arg in args.split():
            cmd.add_argument(arg, type=Path)
        if name == "predict":
            cmd.add_argument("--bound", type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
