"""Supply the already selected OCR pages. Reuse an answer only for identical prompts."""

import argparse
from pathlib import Path
import torch

from passage_memory import corpus
from . import data, infer


def chosen(base, documents, selection):
    pages = data.read(documents)
    picks = {str(v["id"]): v["pages"][0] for v in data.read(selection)}
    rows = data.examples(base, "test")
    data.check(len(rows) == len(picks) == 2204, "different selection")
    return [
        data.Case(
            row.key, row.group, corpus.Input(pages[picks[row.key]]["text"], row.prompt.question)
        )
        for row in rows
    ]


def changed(rows, base):
    data.check([r.key for r in rows] == [x["key"] for x in base], "different question ids")
    data.check(
        all(
            corpus.digest(r.prompt.question) == x["question"]
            for r, x in zip(rows, base, strict=True)
        ),
        "different questions",
    )
    return [
        i
        for i, (r, x) in enumerate(zip(rows, base, strict=True))
        if corpus.digest(r.prompt.context) != x["digest"]
    ]


def search(model, folder, binary, base, documents, selection, original, out, device="cpu"):
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.40)
        torch.backends.cuda.matmul.allow_tf32 = False
    rows = chosen(base, documents, selection)
    origin = data.read(original)
    entries = origin["items"]
    idx = changed(rows, entries)
    net = infer.Engine(model, folder, binary, device)
    data.check(net.paired == origin["paired"] and origin["kind"] == "image", "different conditions")
    with (out / "currents.bin").open("xb") as file:
        new = net.predict([rows[i] for i in idx], file, 8)
    for i, answer in zip(idx, new, strict=True):
        entries[i] = answer
    data.write(
        out / "answers.json", dict(kind="search", paired=net.paired, items=entries, changed=idx)
    )
    print("search", len(entries), len(idx), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "folder", "binary", "base", "documents", "selection", "original", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    search(**vars(p.parse_args()))
