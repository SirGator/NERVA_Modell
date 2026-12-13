"""Pair each proposed span with the question and its selected source."""

import argparse
from pathlib import Path
from collections import Counter
from binding_reader import panels, data
from passage_memory import corpus as source
from . import sources, form, ask


def groups(raw, base, folder):
    for name, rows in sources.original(raw, base).items():
        tasks = sources.tasks_for(rows)
        items = data.read(folder / name / "answers.json")
        selected = sources.choices(tasks, items)
        lookup = {x["key"]: x["answers"]["paired"] for x in items}
        for row, (_, qs, docs) in zip(rows, tasks, strict=True):
            whole = []
            for i, q in enumerate(qs):
                a = selected[row.key][i]
                whole.append((q, docs[a["source"]], a, a["answer"] == row.prompt.evidence[i]))
                if len(docs) == 2:
                    j = docs.index(row.contexts[1 - i])
                    other = lookup[f"{row.key}/{i}/{j}"]
                    data.check(row.prompt.evidence[i] not in docs[j], "ambiguous negative")
                    yield name + "_removed", [(q, docs[j], other, False)]
            yield name, whole


def external(path, prior, extra):
    tasks = list(panels.xquad(path))
    distractors = data.read(extra / "xquad/answers.json")
    panels.verify_rows(panels.question_rows(tasks, False), distractors)
    old = data.read(prior / "xquad/answers.json")["items"]
    index = {panels.address(x): x["answers"]["paired"] for x in old + distractors}
    gold = data.examples(path, "xquad", True)
    for (key, _, q, text, negative), target in zip(tasks, gold, strict=True):
        data.check(key == target.key and q == target.prompt.question, "wrong question")
        for name, docs in (("xquad", [text] + negative), ("xquad_removed", negative)):
            options = [(doc, index[source.digest(q) + "-" + source.digest(doc)]) for doc in docs]
            doc, a = min(options, key=lambda pair: (-pair[1]["margin"], source.digest(pair[0])))
            data.check(a["answer"] == doc[a["start"] : a["end"]], "span mismatch")
            yield name, [(q, doc, a, any(a["answer"] == x[0] for x in target.targets))]


def evaluate(raw, base, folder, path, prior, extra, reader, out):
    table = form.fit(raw, base)
    data.write(out / "form.json", table)
    threshold = data.read(reader / "threshold.json")["limit"]
    report = {}
    for stream in (groups(raw, base, folder), external(path, prior, extra)):
        for name, pack in stream:
            entry = report.setdefault(name, Counter())
            entry["n"] += 1
            cases = []
            for q, text, a, ok in pack:
                good = form.possible(q, a["answer"], table)
                word = ask.admitted(*ask.overlap(q, text), a["margin"], threshold, "wort")
                strict = ask.admitted(*ask.overlap(q, text), a["margin"], threshold, "streng")
                cases.append(
                    dict(
                        open=True,
                        word=word,
                        form=good,
                        both=word and good,
                        strict=strict,
                        all=good and strict,
                    )
                )
            for k in cases[0]:
                allowed = all(c[k] for c in cases)
                entry[k] += int(allowed)
                entry[k + "_verbatim"] += int(allowed and all(x[3] for x in pack))
    data.write(out / "report.json", report)
    for name, r in report.items():
        print(
            name, *[(k, r[k], r[k + "_verbatim"]) for k in ("open", "word", "form", "both", "all")]
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "base", "folder", "path", "prior", "extra", "reader", "out"):
        p.add_argument(name, type=Path)
    evaluate(**vars(p.parse_args()))
