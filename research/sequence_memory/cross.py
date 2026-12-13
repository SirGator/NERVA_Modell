"""Cross presentation of statements and questions for the same held-out situation."""
import argparse
from dataclasses import replace
import io
import json
from pathlib import Path
from statistics import median

from . import evaluate as ev, second, transfer


def group(facts,queries):
    stories = list(second.cases())
    source = [r for _,form,r in stories if form==facts]
    prompts = [r for _,form,r in stories if form==queries]
    cases = []
    for a,b in zip(source,prompts,strict=True):
        ev.check(a.answer==b.answer,"crossed targets differ")
        cases.append(replace(a,question=b.question))
    return cases


def run(binary,checkpoint,previous):
    model,digest = ev.load(checkpoint)
    detail = ev.load(previous)[0]["detail"]
    result = {}
    for facts in ("mixed","everyday"):
        for queries in ("mixed","everyday"):
            rows = group(facts,queries)
            traces = io.StringIO()
            tokens = ev.native(binary,checkpoint,rows,"full",model,traces)
            if facts==queries:
                old = [x["tokens"] for x in detail if x["model"]=="after" and x["style"]==facts]
                ev.check(tokens==old,"unmatched original answers")
            records = []
            for row,answer,line in zip(rows,tokens,traces.getvalue().splitlines(),strict=True):
                trace = json.loads(line)[-1]
                weakest = min(s["strength"] or 0. for s in trace["steps"]) if trace["ended"] else 0.
                metrics = transfer.judge(row,answer,second.CITIES)
                records.append(dict(question=row.question,target=row.answer,tokens=answer,
                                    weakest=weakest,**metrics))
            result[facts+"-"+queries] = dict(total=len(records),correct=sum(r["exact"] for r in records),
                locations=sum(r["locations"] for r in records),median=median(r["weakest"] for r in records),
                high_errors=sum(not r["exact"] and r["weakest"]>=.9 for r in records),detail=records)
    ev.check(ev.load(checkpoint)[1]==digest,"reader changed")
    return dict(model=digest,results=result)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","checkpoint","previous","out"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    study = run(args.binary.resolve(),args.checkpoint,args.previous)
    with args.out.open("x") as f:
        json.dump(study,f,indent=2,ensure_ascii=False)
    for label,record in study["results"].items():
        print(label,{k:v for k,v in record.items() if k!="detail"})
