"""Post-hoc sensitivity of the CLI filter to removal of a question's own source."""

import argparse
from pathlib import Path
from binding_reader import data
from passage_memory import corpus as source
from . import ask, sources


def evaluate(raw, base, folder, reader, out):
    rule = data.read(reader / "threshold.json")
    data.check(
        rule["weights"] == data.read(reader / "fit.json")["weights"]
        and rule["binary"] == data.digest(reader / "binding_read"),
        "changed gate",
    )
    report = {}
    for name, rows in sources.original(raw, base).items():
        tasks = sources.tasks_for(rows)
        items = data.read(folder / name / "answers.json")
        choices = sources.choices(tasks, items)
        by_key = {r["key"]: r for r in items}
        for mode in ("wort", "streng", "offen"):
            accepted = correct = wrong_source = 0
            for row, (_, questions, docs) in zip(rows, tasks, strict=True):
                ok = []
                false_positive = []
                exact = []
                for i, q in enumerate(questions):
                    found = choices[row.key][i]
                    doc = docs[found["source"]]
                    ok.append(
                        ask.admitted(*ask.overlap(q, doc), found["margin"], rule["limit"], mode)
                    )
                    exact.append(found["answer"] == row.prompt.evidence[i])
                    if len(docs) > 1:
                        other = docs.index(row.contexts[1 - i])
                        item = by_key[f"{row.key}/{i}/{other}"]
                        text = docs[other]
                        data.check(
                            source.digest(text) == item["digest"]
                            and row.prompt.evidence[i] not in text,
                            "unexpected evidence",
                        )
                        false_positive.append(
                            ask.admitted(
                                *ask.overlap(q, text),
                                item["answers"]["paired"]["margin"],
                                rule["limit"],
                                mode,
                            )
                        )
                accepted += int(all(ok))
                correct += int(all(ok) and all(exact))
                wrong_source += sum(false_positive)
            report[f"{name}-{mode}"] = dict(
                n=len(rows),
                accepted=accepted,
                exact=correct,
                without_source=wrong_source if len(rows[0].contexts) == 2 else None,
            )
    data.write(out, report)
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "base", "folder", "reader", "out"):
        p.add_argument(name, type=Path)
    evaluate(**vars(p.parse_args()))
