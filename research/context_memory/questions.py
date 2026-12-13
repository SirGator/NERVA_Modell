"""Prepare the GermanQuAD text/question files for independent inference."""
import argparse
from pathlib import Path

from passage_memory import corpus as c
from document_memory import corpus as docs


def extract(base,out,live=None,bank=None):
    rows = c.read(base,"test")
    if live:
        texts = docs.read(bank)
        opened = docs.read(live/"test/live.json")
        choices = docs.read(live/"test/decisions.json")
        original = docs.question_order(docs.load(base,None,"test"))
        selected = {}
        for case,block,d in zip(original,opened,choices,strict=True):
            winner = block[d["winner"]]
            text = texts[winner["address"]]
            c.check(winner["answer"]==text[winner["start"]:winner["end"]],"missing first quote")
            selected[case.key] = [text,case.question]
        pairs = [selected["g"+str(row.identity)] for row in rows]
        c.check(all(q==r.prompt.question for (_,q),r in zip(pairs,rows,strict=True)),"wrong questions")
    else:
        pairs = [[r.prompt.context,r.prompt.question] for r in rows]
    docs.write(out,pairs)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--live",type=Path)
    p.add_argument("--bank",type=Path)
    args = p.parse_args()
    c.check(bool(args.live)==bool(args.bank),"retrieval needs both files")
    extract(**vars(args))
