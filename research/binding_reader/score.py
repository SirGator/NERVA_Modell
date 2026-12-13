"""Only after both trained readers and all predictions have been frozen."""

import argparse
from collections import defaultdict
from pathlib import Path
import numpy as np
from context_memory import pairs
from passage_memory import corpus, measure
from visual_reader import compare as visual_compare
from visual_reader.pages import data as image_data
from visual_reader.score import Bootstrap
from . import compare, data, source
from .data import check, read, write


def quote(text, entry):
    a, b = entry["start"], entry["end"]
    check(0 <= a < b <= len(text) and text[a:b] == entry["answer"], "span outside source")
    return entry["answer"]


def check_prompt(row, entry):
    check(
        row.key == entry["key"]
        and corpus.digest(row.prompt.context) == entry["digest"]
        and corpus.digest(row.prompt.question) == entry["question"],
        "wrong text or question",
    )


def rated(answer, targets):
    return measure.credit(answer, targets) if answer else dict(f1=0.0, exact=0, verbatim=0)


def assess(rows, answers):
    check(len(rows) == len(answers) > 0, "incomplete answers")
    return [
        dict(key=r.key, answer=x, **rated(x, r.targets)) for r, x in zip(rows, answers, strict=True)
    ]


def collect(rows, answers):
    records = {k: assess(rows, v) for k, v in answers.items()}
    bootstrap = Bootstrap([r.group for r in rows], 11311)
    results = {}
    for name, pred in records.items():
        changes = {}
        if name != "paired":
            actual = records["paired"]
            changes = {
                k: bootstrap.paired([x[k] for x in actual], [x[k] for x in pred])
                for k in ("f1", "exact")
            }
            changes["different"] = sum(
                a["answer"] != b["answer"] for a, b in zip(actual, pred, strict=True)
            )
        results[name] = dict(
            **measure.mean(pred),
            empty=sum(not x["answer"] for x in pred),
            total_exact=sum(x["exact"] for x in pred),
            paired_minus_this=changes,
        )
    return dict(n=len(rows), groups=bootstrap.n, results=results), records


def predictions(rows, kind, paths):
    answers = {}
    for label, paired in [("paired", True), ("additive", False)]:
        raw = read(paths[label] / kind / "answers.json")
        check(
            raw["kind"] == kind and raw["paired"] == paired and raw.get("training", label) == label,
            "different condition",
        )
        entries = raw["items"]
        for r, v in zip(rows, entries, strict=True):
            check_prompt(r, v)
        modes = (
            {"paired": "paired", "held": "held", "disconnected": "additive"}
            if paired
            else {"additive": "additive"}
        )
        for k, m in modes.items():
            answers[k] = [
                quote(r.prompt.context, x["answers"][m]) for r, x in zip(rows, entries, strict=True)
            ]
    return answers


def previous(rows, kind, paths):
    if kind in ("mlqa", "test"):
        prior = read(paths["old_text"] / kind / "decisions.json")
        check(
            [v["key"] for v in prior] == [pairs.address(r.prompt) for r in rows], "previous order"
        )
        return [
            quote(r.prompt.context, v["outputs"]["join-2-15"])
            for r, v in zip(rows, prior, strict=True)
        ]
    folder = paths[{"xquad": "old_xquad", "image": "image", "search": "selection"}[kind]]
    raw = read(folder / "answers.json")
    check(raw["choice"] == "join-2-15", "old decision rule changed")
    old = {str(v["id"]): v for v in raw["answers"]}
    check(len(old) == len(raw["answers"]) == len(rows), "missing old decisions")
    if kind == "xquad":
        q = read(folder / "questions.json")
        check(
            q
            == [
                dict(id=r.key, question=r.prompt.question, page=corpus.digest(r.prompt.context))
                for r in rows
            ],
            "wrong old question set",
        )
    result = []
    for r in rows:
        rec = old[r.key]
        check(rec["digest"] == corpus.digest(r.prompt.context), "input mismatch")
        result.append(quote(r.prompt.context, rec))
    return result


def qwen(rows, kind, paths, answers):
    folder = paths["qwen" if kind == "xquad" else "image_reference"]
    cfg = read(folder / "settings.json")
    check(
        cfg["digest"] == visual_compare.DIGEST and cfg["options"] == visual_compare.OPTIONS,
        "wrong reference",
    )
    subset = []
    reference = []
    if kind == "xquad":
        for i, r in enumerate(compare.selection(paths["xquad"])):
            subset.append(r.key)
            reference.append(compare.verify(read(folder / f"{i:04d}.json"), r))
    else:
        samples = visual_compare.sample(
            paths["german"], paths["pages"] / "questions.json", paths["image"] / "text.json"
        )
        for idx, text in samples:
            saved = read(folder / f"{idx}.json")
            reply = saved["reply"]
            check(
                saved["model"] == visual_compare.DIGEST
                and saved["prompt"] == corpus.digest(text)
                and reply["done"]
                and reply["model"] == compare.local.MODEL,
                "different OCR reference",
            )
            subset.append(str(idx))
            reference.append(reply["response"] if reply.get("done_reason") == "stop" else "")
    check(len(set(subset)) == len(subset) == (96 if kind == "xquad" else 48), "different sample")
    position = {r.key: i for i, r in enumerate(rows)}
    idx = [position[k] for k in subset]
    selected = {k: [a[i] for i in idx] for k, a in answers.items()}
    return collect([rows[i] for i in idx], dict(**selected, qwen=reference))


def swapped(rows, answers):
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        groups[r.prompt.context].append(i)
    tests = []
    for ids in groups.values():
        idx = sorted(ids, key=lambda i: rows[i].key)
        for i, j in zip(idx, idx[1:] + idx[:1], strict=True):
            if rows[i].prompt.question != rows[j].prompt.question:
                tests.append((i, j))
    summary = {}
    for name, v in answers.items():
        summary[name] = dict(
            n=len(tests),
            changed=sum(v[i] != v[j] for i, j in tests),
            correct=float(np.mean([rated(v[i], rows[i].targets)["f1"] for i, j in tests])),
            permuted=float(np.mean([rated(v[j], rows[i].targets)["f1"] for i, j in tests])),
        )
    return summary


def score(config, out, core=False):
    paths = {k: Path(v) for k, v in read(config).items()}
    report = {}
    cases = {}
    documents = None if core else paths["image"] / "text.json"
    german = paths["german"]
    kinds = ("xquad", "test", "mlqa") if core else ("xquad", "test", "mlqa", "image", "search")
    for k in kinds:
        if k == "search":
            selected = source.chosen(german, documents, paths["selection"] / "selected.json")
            labels = data.examples(german, "test", True)
            rows = [
                data.Case(x.key, x.group, x.prompt, y.targets)
                for x, y in zip(selected, labels, strict=True)
            ]
            check([x.key for x in rows] == [x.key for x in labels], "different selected rows")
        else:
            rows = data.examples(paths[k] if k in ("xquad", "mlqa") else german, k, True, documents)
        check(len({x.key for x in rows}) == len(rows), "duplicate keys")
        answers = predictions(rows, k, paths)
        if core:
            report[k], cases[k] = collect(rows, answers)
            print(k, report[k]["results"]["additive"]["paired_minus_this"], flush=True)
            continue
        answers["previous"] = previous(rows, k, paths)
        if k == "xquad":
            baseline = read(paths["external"] / "answers.json")
            for r, x in zip(rows, baseline, strict=True):
                check_prompt(r, x)
            answers["published"] = [
                quote(r.prompt.context, x) for r, x in zip(rows, baseline, strict=True)
            ]
            report["swapped"] = swapped(rows, answers)
        report[k], cases[k] = collect(rows, answers)
        if k in ("xquad", "image"):
            report[k + "_sample"], cases[k + "_sample"] = qwen(rows, k, paths, answers)
        if k == "search":
            _, keys = image_data(german, "test")
            addresses = {
                str(v["id"]): v["pages"] for v in read(paths["selection"] / "selected.json")
            }
            right = [keys[x.prompt.context] in addresses[x.key] for x in labels]
            report[k]["correct_pages"] = sum(right)
            report[k]["correct_and_exact"] = {
                name: sum(v["exact"] for v, ok in zip(a, right, strict=True) if ok)
                for name, a in cases[k].items()
            }
        print(
            k,
            len(rows),
            {name: round(100 * v["f1"], 3) for name, v in report[k]["results"].items()},
            flush=True,
        )
    write(out / "report.json", report)
    write(out / "cases.json", cases)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--core", action="store_true", help="Only the three text sets and matched readers"
    )
    score(**vars(p.parse_args()))
