"""Paired source competition. Assess the frozen answers only after ranking all passages."""

import argparse
from pathlib import Path
from passage_memory import corpus, measure
from visual_reader.score import Bootstrap

from . import competition, data, panel_score, panels
from .data import check, read, write


def confidence(rank, kind):
    return rank[0][0] - (rank[1][0] if kind == "gap" else 0)


def record(row, task, cache, rule):
    key, group, q, positive, negative = task
    with_source = competition.ranked(cache, q, [positive, *negative])
    without = competition.ranked(cache, q, negative)
    selected = with_source[0][1] == corpus.digest(positive)
    exact = None
    literal = None
    if row is not None:
        check(key == row.key and row.prompt == corpus.Input(positive, q), "mismatched task")
        literal = any(gold in t for gold, _ in row.targets for t in negative)
        response = cache[corpus.digest(q) + "-" + corpus.digest(positive)]
        check(
            positive[response["start"] : response["end"]] == response["answer"],
            "span outside source",
        )
        exact = measure.credit(response["answer"], row.targets)["exact"]
    pairs = {}
    for kind in ("level", "gap"):
        accepted = confidence(with_source, kind) > rule[kind]
        absent = confidence(without, kind) > rule[kind]
        if kind == "gap":
            a, b = without[0][0], without[1][0]
            p = cache[corpus.digest(q) + "-" + corpus.digest(positive)]["margin"]
            k = rule["gap"]
            check(
                (absent and not accepted) == (a - b > k and a - k <= p <= a + k),
                "release_iff violated",
            )
        correct = accepted and selected
        pairs[kind] = dict(
            accepted=int(accepted),
            accepted_correct=int(correct),
            wrong_source_only=int(absent),
            new_after_removal=int(absent and not accepted),
        )
        if row is not None:
            pairs[kind].update(
                correct_exact=int(correct and exact), absent_no_literal=int(absent and not literal)
            )
    return dict(key=key, group=group, selected=selected, literal=literal, **pairs)


def summarize(records, paired):
    result = dict(n=len(records), selected=sum(r["selected"] for r in records))
    if records[0]["literal"] is not None:
        result["literal"] = sum(r["literal"] for r in records)
    for k in ("level", "gap"):
        result[k] = {m: sum(r[k][m] for r in records) for m in records[0][k]}
    check(result["level"]["new_after_removal"] == 0, "absolute rule inconsistent")
    if paired:
        boot = Bootstrap([r["group"] for r in records], 11311)
        result["gap_minus_level"] = {
            m: boot.paired([r["gap"][m] for r in records], [r["level"][m] for r in records])
            for m in ("accepted_correct", "wrong_source_only", "correct_exact")
        }
    return result


def compare(base, folder, xq, path, model, binary, saved, predictions, run, out):
    rule = read(run / "thresholds.json")
    check(
        rule == competition.calibration(base, folder, saved)
        and rule["binary"] == data.digest(binary),
        "changed rule",
    )
    report = {"rule": rule}
    for part in ("mlqa", "xquad", "dpr"):
        if part == "dpr":
            tasks = panels.dpr(folder, base, False)
            labels = [None] * len(tasks)
        else:
            src = xq if part == "xquad" else path
            tasks = list(competition.tasks(data.examples(src, part)))
            if part == "xquad":
                check(tasks == list(panels.xquad(src)), "different BM25 rankings")
            labels = data.examples(src, part, True)
        rows = panels.question_rows(tasks, part == "dpr")
        root = run if part == "mlqa" else saved / part
        items = read(root / "answers.json")
        panels.verify_rows(rows, items)
        if part == "mlqa":
            report["windows"] = panel_score.replay(rows, items, data.Tokenizer(model), binary, root)
        cache = competition.decisions(items)
        if part != "dpr":
            prior = read(predictions / part / "answers.json")
            check(prior["kind"] == part and prior["paired"], "different reader")
            for item, row in zip(prior["items"], labels, strict=True):
                key = corpus.digest(row.prompt.question) + "-" + corpus.digest(row.prompt.context)
                check(panels.address(item) == key and row.key == item["key"], "different question")
                answer = item["answers"]["paired"]
                if key in cache:
                    check(cache[key] == answer, "ambiguous duplicate")
                cache[key] = answer
        records = [record(row, task, cache, rule) for task, row in zip(tasks, labels, strict=True)]
        report[part] = summarize(records, part != "dpr")
        write(out / (part + ".json"), records)
        print(part, report[part]["level"], report[part]["gap"], flush=True)
    write(out / "report.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in (
        "base",
        "folder",
        "xq",
        "path",
        "model",
        "binary",
        "saved",
        "predictions",
        "run",
        "out",
    ):
        p.add_argument(name, type=Path)
    compare(**vars(p.parse_args()))
