"""Choose readout settings from the GermanQuAD development split only."""
import argparse
from pathlib import Path

from passage_memory import corpus as c, features as ft, measure
from document_memory import corpus as docs
from . import pairs, predict, vote


def select(metrics):
    def best(options):
        return max(options,key=lambda k:metrics[k]["f1"])
    return dict(selected=best(["first","second",*vote.GRID]),
                vote_first=best(k for k,r in vote.GRID.items() if not r["quarters"]),
                vote_second=best(k for k,r in vote.GRID.items() if r["quarters"]==4),
                together=best(k for k,r in vote.GRID.items() if 0 < r["quarters"] < 4),
                unchanged=best(k for k,r in vote.GRID.items() if not r["combine"]),
                recombined=best(k for k,r in vote.GRID.items() if r["combine"]))


def develop(binary,original,first,second,base,vectors,paired,out):
    inputs = [r.prompt for r in c.read(base,"dev")]
    net = predict.Network(binary,original,first,second,ft.cached(vectors),pairs.cached(paired))
    raw = predict.infer(net,inputs,list(vote.GRID),out/"signals")
    docs.write(out/"decisions.json",raw)
    labels = c.read(base,"dev",True)
    c.check(len(labels)==977 and all(row["key"]==pairs.address(v.prompt)
            for row,v in zip(raw,labels,strict=True)),"wrong development questions")
    metrics = {}
    for key in ["first","second",*vote.GRID]:
        results = [measure.credit(row["outputs"][key]["answer"],v.targets)
                   for row,v in zip(raw,labels,strict=True)]
        metrics[key] = measure.mean(results)
    modes = select(metrics)
    docs.write(out/"report.json",metrics)
    checks = []
    for row in raw:
        for key,actual in zip(vote.GRID,row["record"]["votes"],strict=True):
            checks.append(vote.audit(row["record"],key,actual))
    docs.write(out/"controls.json",dict(n=len(checks),rounding=sum(int(v["other"]) for v in checks),
               maximum=max(v["loss"] for v in checks)))
    docs.write(out/"decision.json",dict(modes=modes,grid=vote.GRID,identity=net.identity))
    print("choice",modes,flush=True)
    print("f1",{k:round(metrics[k]["f1"],6) for k in ["first","second",*modes.values()]},flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","original","first","second","base","vectors","paired","out"):
        p.add_argument(name,type=Path)
    develop(**vars(p.parse_args()))
