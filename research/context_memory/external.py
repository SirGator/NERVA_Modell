"""Prepare the German MLQA test without supplying its answer key to the reader."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import time

import numpy as np

from passage_memory import corpus as c, encode
from document_memory import corpus as docs


SOURCE = "https://dl.fbaipublicfiles.com/MLQA/MLQA_V1.zip"
ARCHIVE = "246e8089933d13007fe80684d5c5c0713d6834cf8b3b4a0ec7c66f0a0d2baac8"
DE = "0b0199b8a7f6422668e9de296d43a688e23a6be1b61eac39754b854c4044d326"
EXTRA = "c60546f273b3951da2e1fcad1f078d9d422f02b0a49e31fdeca41f6bd48e4b2e"


@dataclass(frozen=True)
class Case:
    key: str
    article: str
    prompt: c.Input
    targets: tuple


def mlqa(path, labels=False, extra=False):
    c.verify(path, EXTRA if extra else DE)
    rows = []
    for doc in json.loads(path.read_bytes())["data"]:
        for passage in doc["paragraphs"]:
            for item in passage["qas"]:
                q = c.Input(passage["context"], item["question"])
                targets = tuple((v["text"],v["answer_start"]) for v in item["answers"]) if labels else ()
                rows.append(Case(item["id"],doc["title"],q,targets))
    c.check(len({v.key for v in rows}) == len(rows) == (512 if extra else 4517), "unexpected MLQA split")
    c.check(len({v.article for v in rows}) == (281 if extra else 2525), "unexpected title count")
    return rows


def prepare(path, base, out, extra=False):
    start = time.perf_counter()
    rows = mlqa(path,extra=extra)
    docs.write(out/"prompts.json", [[r.prompt.context,r.prompt.question] for r in rows])
    passages = {r.prompt.context for r in rows}
    normalize = lambda s:" ".join(s.casefold().split())
    questions = {normalize(r.prompt.question) for r in rows}
    for split in ("fit","dev","test"):
        source = c.read(base,split)
        c.check(passages.isdisjoint(r.prompt.context for r in source) and
                questions.isdisjoint(normalize(r.prompt.question) for r in source),
                "overlap with GermanQuAD")
    texts = sorted(passages | {r.prompt.question for r in rows}, key=c.digest)
    encoder = encode.Encoder(base/"representation", threads=2)
    folder = out/"vectors"
    folder.mkdir()
    for i, text in enumerate(texts,1):
        vector = encoder(text)
        c.check(vector.shape == (len(c.words(text)),384) and vector.dtype == np.float16, "bad vectors")
        with encode.cache(folder,text).open("xb") as file:
            np.save(file,vector,allow_pickle=False)
        if i%250 == 0 or i == len(texts):
            print(i, len(texts), round(time.perf_counter()-start,1), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("path","base","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--extra",action="store_true")
    prepare(**vars(p.parse_args()))
