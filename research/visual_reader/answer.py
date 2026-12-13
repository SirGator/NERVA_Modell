"""Frozen German question reader. All paths return evidence in their own input."""

import argparse
from hashlib import sha256
from pathlib import Path
import time
from passage_memory import corpus, encode
from context_memory import predict, blind, pairs
from .image import read, write, check


class Answerer:
    def __init__(self, reader, representation, threads=1):
        self.encoder = encode.Encoder(representation, threads=threads)
        self.network = predict.Network(
            reader / "context_read",
            reader / "fast_memory",
            reader / "semantic",
            reader / "learned",
            self.encoder,
            lambda p: pairs.paired(self.encoder, p),
        )
        modes, _ = blind.settings(reader / "decision.json", self.network)
        self.key = modes["selected"]
        self.keys = [] if self.key in ("first", "second") else [self.key]

    def validate_question(self, question):
        ids = self.encoder.tokenizer.encode(question, add_special_tokens=False).ids
        check(
            question.strip() and 1 <= len(ids) <= pairs.QUESTION,
            f"Frage muss zwischen 1 und {pairs.QUESTION} Unterworteinheiten lang sein.",
        )

    def respond(self, items):
        prompts = []
        results = []
        for text, question in items:
            self.validate_question(question)
            if not text.strip():
                results.append(dict(answer="", start=0, end=0, empty=True))
            else:
                check(
                    0 < len(corpus.words(text)) <= 65536, "Text zu lang für einen einzelnen Absatz."
                )
                results.append(None)
                prompts.append(corpus.Input(text, question))
        if prompts:
            predictions = iter(self.network.batch(prompts, self.keys, controls=False))
            for i, result in enumerate(results):
                if result is None:
                    record = next(predictions)
                    choice = record["outputs"][self.key]
                    check(
                        items[i][0][choice["start"] : choice["end"]] == choice["answer"],
                        "span outside source",
                    )
                    results[i] = dict(**choice, empty=False)
            check(next(predictions, None) is None, "leftover decisions")
        return results


def fields(page):
    return page if isinstance(page, str) else page["text"]


def boxes(page, answer):
    if isinstance(page, str) or not answer["answer"]:
        return []
    lo, hi = answer["start"], answer["end"]
    found = [entry["box"] for entry in page["lines"] if entry["end"] > lo and entry["start"] < hi]
    check(found, "answer has no visible line")
    return found


def query(reader, representation, questions, documents, out, threads=1):
    start = time.monotonic()
    engine = Answerer(reader, representation, threads)
    rows = read(questions)
    pages = read(documents)
    result = []
    # Sort for the cached context representation. IDs are used only to reunite answers.
    rows = sorted(rows, key=lambda r: r["page"])
    for first in range(0, len(rows), 8):
        batch = rows[first : first + 8]
        items = [(fields(pages[r["page"]]), r["question"]) for r in batch]
        choices = engine.respond(items)
        for row, answer, item in zip(batch, choices, items, strict=True):
            result.append(
                dict(
                    id=row["id"],
                    page=row["page"],
                    **answer,
                    boxes=boxes(pages[row["page"]], answer),
                    digest=sha256(item[0].encode("utf-8")).hexdigest(),
                )
            )
        if first == 0 or len(result) % 200 == 0 or len(result) == len(rows):
            print(len(result), len(rows), round(time.monotonic() - start, 2), flush=True)
    write(out, dict(choice=engine.key, answers=result))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("reader", "representation", "questions", "documents", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--threads", type=int, default=1)
    query(**vars(p.parse_args()))
