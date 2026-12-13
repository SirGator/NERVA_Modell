"""Read, regenerate and reread untouched MTOP requests. Grade after saving."""

import argparse
from pathlib import Path
from capability_lab.experiment import check, read, save, signature
from continual_reader.corpus import sample
from corroboration.evaluate import write
from .corpus import mtop_rows
from .writer import Writer, Reader, concept, result


def predict(binary, model, study, static, history, data, out):
    reader = Reader(binary, model)
    writer = Writer(binary, study, static, history)
    for lang in ("de", "en"):
        raw, _ = sample(data, lang, "test", False)
        texts = [q.text for q in raw]
        items = reader.decode(texts, [lang] * len(raw))
        print(lang, "read", len(items), flush=True)
        rows = writer.write(items, reader)
        save(
            out / (lang + "_cycle.json.gz"),
            dict(rows=rows, inputs=signature([(q.key, q.text) for q in raw])),
        )
        print(lang, "saved", len(rows), flush=True)


def grade(rows, targets):
    ok = [concept(r["frame"]) == concept(t) for r, t in zip(rows, targets, strict=True)]
    data = dict(n=len(ok), read=sum(ok), changed=sum((q["selected"] or 0) > 0 for q in rows))
    for name, i in (("first", 0), ("selected", None)):
        outputs = [result(q, i) for q in rows]
        same = [q["match"] for q in outputs]
        correct = [concept(q["read"]) == concept(t) for q, t in zip(outputs, targets, strict=True)]
        data[name] = dict(
            present=sum(bool(q["text"]) for q in outputs),
            correct=sum(correct),
            stable=sum(same),
            preserved=sum(u and v for u, v in zip(same, ok, strict=True)),
            false_agreement=sum(u and not v for u, v in zip(same, ok, strict=True)),
            accidental=sum(u and not v for u, v in zip(correct, ok, strict=True)),
        )
    return data


def assess(data, source, out):
    scores = {}
    for lang in ("de", "en"):
        predictions = read(source / (lang + "_cycle.json.gz"))
        raw, _ = sample(data, lang, "test", False)
        check(predictions["inputs"] == signature([(q.key, q.text) for q in raw]), "texts changed")
        targets = [f for _, _, f, _ in mtop_rows(data, lang, "test", False)]
        scores[lang] = grade(predictions["rows"], targets)
        print(lang, scores[lang], flush=True)
    write(out / "cycle.json", scores)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True)
    for fn, names in (
        (predict, "binary model study static history data out"),
        (assess, "data source out"),
    ):
        cmd = sub.add_parser(fn.__name__)
        cmd.set_defaults(fn=fn)
        for k in names.split():
            cmd.add_argument(k, type=Path)
    opt = vars(p.parse_args())
    opt.pop("fn")(**opt)
