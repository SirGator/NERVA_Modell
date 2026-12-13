"""Resume a long question run with sealed batches and unchanged prompts."""

from concurrent.futures import ProcessPoolExecutor
import argparse
from hashlib import sha256
from pathlib import Path
import time
from .answer import Answerer, boxes, fields
from .image import read, write, check


def worker(args):
    rank, workers, reader, representation, questions, documents, out = args
    start = time.monotonic()
    rows = sorted(read(questions), key=lambda r: r["page"])
    pages = read(documents)
    engine = Answerer(reader, representation)
    for first in range(rank * 80, len(rows), workers * 80):
        path = out / f"part-{first:05d}.json"
        if path.exists():
            continue
        result = []
        for i in range(first, min(len(rows), first + 80), 8):
            batch = rows[i : i + 8]
            items = [(fields(pages[r["page"]]), r["question"]) for r in batch]
            for row, answer, item in zip(batch, engine.respond(items), items, strict=True):
                result.append(
                    dict(
                        id=row["id"],
                        page=row["page"],
                        **answer,
                        boxes=boxes(pages[row["page"]], answer),
                        digest=sha256(item[0].encode("utf-8")).hexdigest(),
                    )
                )
        write(path, dict(choice=engine.key, answers=result))
        print(rank, first, len(result), round(time.monotonic() - start, 2), flush=True)


def run(reader, representation, questions, documents, out, workers=2):
    rows = sorted(read(questions), key=lambda r: r["page"])
    stamp = {
        p.name: sha256(p.read_bytes()).hexdigest()
        for p in (questions, documents, reader / "decision.json")
    }
    if (out / "stamp.json").exists():
        check(stamp == read(out / "stamp.json"), "different input")
    else:
        write(out / "stamp.json", stamp)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        list(
            pool.map(
                worker,
                [
                    (i, workers, reader, representation, questions, documents, out)
                    for i in range(workers)
                ],
            )
        )
    records = [read(out / f"part-{j:05d}.json") for j in range(0, len(rows), 80)]
    check(len({r["choice"] for r in records}) == 1, "mixed readers")
    answers = [a for r in records for a in r["answers"]]
    check(
        [(a["page"], a["id"]) for a in answers] == [(r["page"], r["id"]) for r in rows],
        "misordered responses",
    )
    write(out / "answers.json", dict(choice=records[0]["choice"], answers=answers))
    print("verified", len(answers), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("reader", "representation", "questions", "documents", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--workers", type=int, default=2)
    run(**vars(p.parse_args()))
