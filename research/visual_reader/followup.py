"""Audit the two additional blind comparisons, after sealing all responses."""

import argparse
from pathlib import Path
import random

import numpy as np
from fast_memory import local_reference as local
from passage_memory import corpus, measure
from .answer import boxes, fields
from .compare import DIGEST, OPTIONS, sample
from .image import read, write, check, normal
from .pages import data
from .score import Bootstrap


def credit(text, row):
    return measure.credit(text, row.targets) if text else dict(f1=0.0, exact=0, verbatim=0)


def paired(bootstrap, left, right, metrics=("f1", "exact")):
    check([x["id"] for x in left] == [x["id"] for x in right], "changed pairing")
    return {k: bootstrap.paired([x[k] for x in left], [x[k] for x in right]) for k in metrics}


def search(rows, keys, pages, directory, direct, bootstrap):
    queries = [dict(id=r.identity, question=r.prompt.question) for r in rows]
    random.Random(10143).shuffle(queries)
    check(read(directory / "queries.json") == queries, "changed blind questions")
    first = read(directory / "selected.json")
    check([r["id"] for r in first] == [q["id"] for q in queries], "changed selection order")
    picks = {r["id"]: r for r in first}
    batch = read(directory / "answers.json")
    check(batch["choice"] == "join-2-15", "changed answer rule")
    predictions = {r["id"]: r for r in batch["answers"]}
    check(len(predictions) == len(batch["answers"]) == len(picks) == len(rows), "missing results")
    check(set(pages) == set(keys.values()), "different collection")
    by_text = {}
    for key, page in pages.items():
        by_text.setdefault(fields(page), []).append(key)
    results = []
    for r, base in zip(rows, direct, strict=True):
        a = predictions[r.identity]
        pick = picks[r.identity]
        check(all(a[k] == v for k, v in pick.items()), "changed selected page")
        for group in ("initial", "pages"):
            origins = a[group]
            check(origins == sorted(by_text[fields(pages[origins[0]])]), "missing source")
        page = pages[a["pages"][0]]
        text = fields(page)
        value = a["answer"]
        check(a["digest"] == corpus.digest(text) and 1 <= a["opened"] <= 8, "wrong collection")
        check(
            0 <= a["start"] <= a["end"] <= len(text) and text[a["start"] : a["end"]] == value,
            "wrong span",
        )
        check(a["boxes"] == boxes(page, a), "incorrect evidence")
        source = keys[r.prompt.context]
        right = source in a["pages"]
        scores = credit(value, r)
        results.append(
            dict(
                id=r.identity,
                answer=value,
                right=int(right),
                initial=int(source in a["initial"]),
                opened=a["opened"],
                certified=a["certified"],
                sourced=int(right and scores["exact"]),
                same_if_right=int(right and value == base["answer"]),
                **scores,
            )
        )
    totals = {
        k: sum(item[k] for item in results)
        for k in ("right", "initial", "opened", "certified", "sourced", "same_if_right")
    }
    return dict(
        n=len(results),
        **totals,
        **measure.mean(results),
        versus_given=paired(bootstrap, results, direct),
        selection=bootstrap.paired([x["right"] for x in results], [x["initial"] for x in results]),
    ), results


def language(root, folder, documents, directory, rows, direct):
    cfg = read(directory / "settings.json")
    check(cfg["digest"] == DIGEST and cfg["options"] == OPTIONS, "wrong comparison")
    inputs = sample(root, folder / "questions.json", documents)
    check(
        {f"{x}.json" for x, _ in inputs} == {p.name for p in directory.glob("[0-9]*.json")},
        "different comparison sample",
    )
    source = {r.identity: r for r in rows}
    answers = {r["id"]: r for r in direct}
    mine, other = [], []
    for idx, prompt in inputs:
        saved = read(directory / f"{idx}.json")
        reply = saved["reply"]
        check(
            saved["model"] == DIGEST and saved["prompt"] == corpus.digest(prompt),
            "wrong question or model",
        )
        check(
            reply["done"]
            and reply["model"] == local.MODEL
            and 0 < reply["prompt_eval_count"] < OPTIONS["num_ctx"] - OPTIONS["num_predict"],
            "wrong model or length",
        )
        value = reply["response"] if reply.get("done_reason") == "stop" else ""
        other.append(dict(id=idx, answer=value, **credit(value, source[idx])))
        mine.append(answers[idx])
    check(
        len({corpus.article(source[i].prompt.context) for i, _ in inputs}) == len(inputs),
        "repeated article",
    )
    return dict(
        n=len(inputs),
        reader=measure.mean(mine),
        model=measure.mean(other),
        empty=sum(not r["answer"] for r in other),
        versus_model=paired(Bootstrap(np.arange(len(inputs)), 10142), mine, other),
    ), other


def evaluate(root, folder, documents, cases, visual, text, model, out):
    rows, keys = data(root, "test", labels=True)
    truth = read(folder / "original.json")
    check(truth == {v: normal(k) for k, v in keys.items()}, "changed source")
    check(
        read(folder / "questions.json")
        == [
            dict(id=r.identity, page=keys[r.prompt.context], question=r.prompt.question)
            for r in rows
        ],
        "different questions",
    )
    direct = read(cases)
    bootstrap = Bootstrap([corpus.article(r.prompt.context) for r in rows], 10141)
    report, detail = {}, {}
    for name, pages, directory in [
        ("original", truth, text),
        ("visual_11", read(documents), visual),
    ]:
        report[name], detail[name] = search(rows, keys, pages, directory, direct[name], bootstrap)
    report["visual_vs_original"] = paired(
        bootstrap,
        detail["visual_11"],
        detail["original"],
        ("right", "initial", "f1", "exact", "sourced"),
    )
    report["reference"], detail["reference"] = language(
        root, folder, documents, model, rows, direct["visual_11"]
    )
    write(out / "followup.json", report)
    write(out / "details.json", detail)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "folder", "documents", "cases", "visual", "text", "model", "out"):
        p.add_argument(name, type=Path)
    evaluate(**vars(p.parse_args()))
