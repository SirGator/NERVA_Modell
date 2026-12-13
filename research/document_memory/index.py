"""Build a question-only ranking without looking at the test assignments."""
import argparse
from pathlib import Path
import time

from passage_memory import corpus as c, features as ft
from . import corpus, search


def build(data,out):
    fetch = ft.cached(data/"vectors")
    start = time.perf_counter()
    for level,splits in (("fit",["fit"]),("dev",["dev"]),("mixed",["test","xquad"])):
        bank = search.Bank(corpus.read(data/(level+"-bank.json")),fetch)
        corpus.write(out/(level+"-hashes.json"),bank.hashes)
        print(level,len(bank.texts),len(bank.windows),round(time.perf_counter()-start,1),flush=True)
        for split in splits:
            if split=="fit":
                queries = [q for q,_ in corpus.read(data/"lessons.json")]
            else:
                queries = corpus.read(data/(split+"-questions.json"))
            predictions = bank.candidates(queries)
            c.check(len(predictions)==len(queries) and
                    all(c.digest(q)==r["query"] for q,r in zip(queries,predictions,strict=True)),
                    "misaligned queries")
            corpus.write(out/(split+"-ranking.json"),predictions)
            print(split,len(predictions),round(time.perf_counter()-start,1),flush=True)
        del bank


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data","out"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    build(args.data,args.out)
