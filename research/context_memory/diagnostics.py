"""Descriptive length groups and paired changes in exact agreement on German MLQA."""
import argparse
from pathlib import Path
from statistics import mean

from document_memory import corpus as docs
from passage_memory import corpus as c, measure
from . import brief, external, pairs, score


def analyze(source,folder,extra):
    rows = external.mlqa(source,True,extra=extra)
    decisions = docs.read(folder/"decisions.json")
    modes = docs.read(folder/"audit.json")["modes"]
    old = modes["default"] if extra else "first"
    new = modes["selected"]
    lengths = [min(brief.length(s) for s,_ in row.targets) for row in rows]
    texts = {k:[] for k in dict.fromkeys(["first","second",old,new])}
    for case,record in zip(rows,decisions,strict=True):
        c.check(pairs.address(case.prompt)==record["key"],"different question or text")
        for key in texts:
            item = record["outputs"][key]
            c.check(case.prompt.context[item["start"]:item["end"]]==item["answer"],"different quote")
            texts[key].append(item["answer"])
    credits = {k:[measure.credit(s,row.targets) for s,row in zip(values,rows,strict=True)]
               for k,values in texts.items()}

    def group(indices):
        summary = {k:dict(**measure.mean([values[i] for i in indices]),
                          length=mean(brief.length(texts[k][i]) for i in indices))
                   for k,values in credits.items()}
        return dict(n=len(indices),reference=mean(lengths[i] for i in indices),scores=summary)

    def agreement(key):
        return [dict(f1=item["exact"]) for item in credits[key]]

    groups = {f"{a}-{b}":group(idx) for a,b in [(0,1),(2,3),(4,7),(8,15),(16,max(lengths))]
              if (idx:=[i for i,n in enumerate(lengths) if a<=n<=b])}
    return dict(previous=old,selected=new,all=group(range(len(rows))),by_length=groups,
                empty=sum(n==0 for n in lengths),
                exact_change=score.paired([r.article for r in rows],agreement(new),agreement(old)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source","folder","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--extra",action="store_true")
    args = p.parse_args()
    docs.write(args.out,analyze(args.source,args.folder,args.extra))
