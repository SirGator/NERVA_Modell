"""Independently replay all candidate passages and measure the locked abstention rule."""

import argparse
from pathlib import Path
from passage_memory import corpus
from . import data, infer, panels
from .data import check, read


def replay(rows, items, tk, binary, folder):
    panels.verify_rows(rows, items)
    windows = [tk.windows(row.prompt) for row in rows]
    order = infer.order(windows)
    with (folder / "currents.bin").open("rb") as f:
        stream = ((i, k, infer.next_frame(f, True, windows[i][k].size)) for i, k in order)
        actual = infer.run(rows, windows, True, binary, stream)
        check(f.read(1) == b"" and items == actual, "changed predictions")
    return len(order)


def report(base, folder, xq, model, weights, binary, saved, predictions, out):
    rule = read(saved / "threshold.json")
    check(
        rule["weights"] == data.digest(weights / "reader.safetensors")
        and rule["binary"] == data.digest(binary)
        and rule["source"] == data.digest(saved / "calibration/answers.json"),
        "calibration provenance",
    )
    tk = data.Tokenizer(model)
    result = {"rule": rule, "windows": {}}
    cutoff = rule["limit"]
    for part in ("calibration", "dpr", "xquad"):
        tasks = (
            list(panels.xquad(xq))
            if part == "xquad"
            else panels.dpr(folder, base, part == "calibration")
        )
        rows = panels.question_rows(tasks, part == "dpr")
        root = saved / part
        items = read(root / "answers.json")
        result["windows"][part] = replay(rows, items, tk, binary, root)
        if part == "xquad":
            original = read(predictions)
            check(original["paired"] and original["kind"] == "xquad", "unexpected predictions")
            for item, (key, _, q, text, _) in zip(original["items"], tasks, strict=True):
                check(
                    item["key"] == key
                    and item["question"] == corpus.digest(q)
                    and item["digest"] == corpus.digest(text),
                    "wrong original",
                )
            items += original["items"]
        values = panels.values(tasks, items)
        if part == "calibration":
            maxima = [v["rival"] for v in values]
            check(
                panels.threshold(maxima) == cutoff
                and rule["admitted"] == sum(m > cutoff for m in maxima)
                and rule["n"] == len(tasks),
                "changed threshold",
            )
            continue
        result[part] = panels.evaluate(values, cutoff)
        if part == "dpr":
            for group in ("fit", "dev"):
                result[part + "_" + group] = panels.evaluate(
                    [r for r in values if r["group"] == group], cutoff
                )
        else:
            labels = data.examples(xq, "xquad", True)
            contains = []
            for row, task in zip(labels, tasks, strict=True):
                check(row.key == task[0], "wrong reference")
                contains.append(any(gold in t for gold, _ in row.targets for t in task[-1]))
            for hit, name in ((True, "literal"), (False, "no_literal")):
                result[part + "_" + name] = panels.evaluate(
                    [r for r, b in zip(values, contains, strict=True) if b == hit], cutoff
                )
    data.write(out, result)
    print(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in (
        "base",
        "folder",
        "xq",
        "model",
        "weights",
        "binary",
        "saved",
        "predictions",
        "out",
    ):
        p.add_argument(name, type=Path)
    report(**vars(p.parse_args()))
