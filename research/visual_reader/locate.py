"""Select pages from their transcriptions, without answer labels or a source ID."""

import argparse
from functools import lru_cache
from pathlib import Path
import time
from passage_memory import corpus
from document_memory import search, read as document, policy, run
from .answer import Answerer, boxes, fields
from .image import read, write, check


class Finder:
    def __init__(self, reader, pages, engine):
        index = {}
        for name, page in pages.items():
            text = fields(page)
            if text.strip():
                index.setdefault(text, []).append(name)
        self.texts = sorted(index, key=corpus.digest)
        self.origins = [sorted(index[t]) for t in self.texts]
        check(self.texts, "Keine Zeilen erkannt.")
        self.engine = engine
        if len(self.texts) == 1:
            return
        encoder = lru_cache(maxsize=len(self.texts) + 3072)(engine.encoder)
        self.bank = search.Bank(self.texts, encoder)
        self.plan = run.frozen(reader / "policy.json", reader / "fast_memory")
        self.verifier = document.Reader(reader / "fast_memory", reader, self.texts, encoder)

    def locate(self, questions):
        if len(self.texts) == 1:
            return [
                dict(pages=self.origins[0], initial=self.origins[0], opened=1, certified=True)
                for _ in questions
            ]
        ranked = self.bank.candidates(questions)
        for q, r in zip(questions, ranked, strict=True):
            policy.validate(r, q, len(self.texts))
        opened = policy.active(
            self.verifier, questions, ranked, self.plan["gate"], self.plan["scale"]
        )
        result = []
        for r, rows in zip(ranked, opened, strict=True):
            selected = policy.choose(r, rows, self.plan["scale"])
            winner = rows[selected["winner"]]["address"]
            result.append(
                dict(
                    pages=self.origins[winner],
                    initial=self.origins[r["order"][0]],
                    opened=len(rows),
                    certified=selected["certified"],
                )
            )
        return result


def ask_all(reader, representation, questions, documents, out):
    start = time.monotonic()
    pages = read(documents)
    rows = read(questions)
    check(all(set(r) == {"question", "id"} for r in rows), "unexpected metadata")
    engine = Answerer(reader, representation)
    idx = Finder(reader, pages, engine)
    print("pages", len(idx.texts), round(time.monotonic() - start, 2), flush=True)
    found = []
    for j in range(0, len(rows), 128):
        current = rows[j : j + 128]
        picked = idx.locate([r["question"] for r in current])
        found.extend(dict(id=r["id"], **sel) for r, sel in zip(current, picked, strict=True))
        print("selected", len(found), round(time.monotonic() - start, 2), flush=True)
    write(out / "selected.json", found)
    order = sorted(range(len(rows)), key=lambda i: found[i]["pages"][0])
    answers = []
    for first in range(0, len(rows), 8):
        batch = order[first : first + 8]
        items = [(fields(pages[found[i]["pages"][0]]), rows[i]["question"]) for i in batch]
        for i, answer, (source, _) in zip(batch, engine.respond(items), items, strict=True):
            page = pages[found[i]["pages"][0]]
            answers.append(
                dict(**found[i], **answer, boxes=boxes(page, answer), digest=corpus.digest(source))
            )
        if len(answers) % 200 == 0 or len(answers) == len(rows):
            print("answered", len(answers), round(time.monotonic() - start, 2), flush=True)
    write(out / "answers.json", dict(choice=engine.key, answers=answers))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("reader", "representation", "questions", "documents", "out"):
        p.add_argument(name, type=Path)
    ask_all(**vars(p.parse_args()))
