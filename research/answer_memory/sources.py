"""Collect real reader decisions. The writer never receives context IDs, spans or labels."""

import argparse
from pathlib import Path
import time
from binding_reader import data, infer
from passage_memory import corpus as source
from . import corpus, lessons, encode

check = data.check


def rank(engine, tasks, file=None, batch=4):
    requests = []
    for key, questions, texts in tasks:
        for i, q in enumerate(questions):
            for j, text in enumerate(texts):
                requests.append(data.Case(f"{key}/{i}/{j}", "", source.Input(text, q)))
    items = engine.predict(requests, file, batch)
    return choices(tasks, items), items


def choices(tasks, items):
    addresses = {item["key"]: item for item in items}
    check(
        len(addresses) == len(items) == sum(len(q) * len(t) for _, q, t in tasks),
        "incomplete sources",
    )
    results = {}
    for key, questions, texts in tasks:
        found = []
        for i, q in enumerate(questions):
            candidates = []
            for j, text in enumerate(texts):
                item = addresses[f"{key}/{i}/{j}"]
                a = item["answers"]["paired"]
                check(
                    item["question"] == source.digest(q)
                    and item["digest"] == source.digest(text)
                    and 0 <= a["start"] < a["end"] <= len(text)
                    and a["answer"] == text[a["start"] : a["end"]],
                    "untraceable quote",
                )
                candidates.append(dict(**a, source=j, digest=item["digest"]))
            found.append(min(candidates, key=lambda x: (-x["margin"], x["digest"])))
        results[key] = found
    return results


def just_input(rows):
    return [corpus.Case(r.key, r.group, r.split, r.prompt) for r in rows]


def with_reader(rows, choices):
    check({x.key for x in rows} == set(choices), "mismatched selection")
    return [
        corpus.Case(
            r.key,
            r.group,
            r.split,
            corpus.Prompt(r.prompt.questions, tuple(x["answer"] for x in choices[r.key])),
        )
        for r in rows
    ]


def tasks_for(rows):
    # Source positions are sorted by a content hash.
    return [(r.key, r.prompt.questions, sorted(r.contexts, key=source.digest)) for r in rows]


def original(raw, base):
    return dict(
        real=corpus.german(raw, base, "test", contexts=True),
        known=lessons.samples("test"),
        novel=lessons.samples("test", novel=True),
    )


def xquad(path, prior):
    old = data.read(prior / "xquad/answers.json")
    check(old["kind"] == "xquad" and old["paired"] and "training" not in old, "different model")
    rows = []
    for r, item in zip(data.examples(path, "xquad"), old["items"], strict=True):
        text, q = r.prompt.context, r.prompt.question
        a = item["answers"]["paired"]
        check(
            item["key"] == r.key
            and item["question"] == source.digest(q)
            and item["digest"] == source.digest(text)
            and text[a["start"] : a["end"]] == a["answer"],
            "alignment",
        )
        rows.append(corpus.Case(r.key, r.group, "test", corpus.Prompt((q,), (a["answer"],))))
    return rows


def groups(raw, base, path, prior, folder):
    output = {}
    for name, rows in original(raw, base).items():
        entries = data.read(folder / name / "answers.json")
        selected = choices(tasks_for(rows), entries)
        check(selected == data.read(folder / name / "selected.json"), "source changed")
        output[name] = just_input(rows)
        output[name + "_read"] = with_reader(rows, selected)
    output["xquad"] = xquad(path, prior)
    output["flip"] = just_input(lessons.samples("test", flip=True))
    output["shift"] = just_input(lessons.samples("test", shift=True))
    return output


def collect(raw, base, model, weights, binary, out, device="cpu"):
    start = time.monotonic()
    encode.prepare(device)
    net = infer.Engine(model, weights, binary, device)
    check(net.paired, "unexpected reader")
    for group, rows in original(raw, base).items():
        root = out / group
        root.mkdir()
        tasks = tasks_for(rows)
        with (root / "currents.bin").open("xb") as f:
            selected, items = rank(net, tasks, f, 8)
        data.write(root / "answers.json", items)
        data.write(root / "selected.json", selected)
        print(group, len(selected), len(items), round(time.monotonic() - start, 1), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("raw", "base", "model", "weights", "binary", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    collect(**vars(p.parse_args()))
