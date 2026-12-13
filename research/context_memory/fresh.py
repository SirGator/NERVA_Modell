"""Evaluate short output only after its choice and the extra blind readings are sealed."""
import argparse
from pathlib import Path
import numpy as np

from passage_memory import corpus as c, features as ft, measure
from document_memory import corpus as docs
from . import blind, brief, external, pairs, predict, score


def run(binary,original,first,second,questions,vectors,paired,decision,style,out):
    inputs = [c.Input(*row) for row in docs.read(questions)]
    c.check(len(inputs)==512,"missing questions")
    net = predict.Network(binary,original,first,second,ft.cached(vectors),pairs.cached(paired))
    modes,_ = blind.settings(decision,net)
    main = modes["selected"]
    short = brief.settings(style,decision)
    keys = [k for k in (main,short) if k not in ("first","second")]
    records = predict.infer(net,inputs,keys,out/"signals")
    docs.write(out/"decisions.json",records)
    checks = blind.verify(records,keys)
    docs.write(out/"audit.json",dict(modes=dict(selected=short,default=main),keys=keys,checks=checks))
    print("verified",len(records),len(keys),flush=True)


def evaluate(source,original,questions,readings,script,out):
    predictions = docs.read(readings/"decisions.json")
    settings = docs.read(readings/"audit.json")
    inputs = docs.read(questions)
    cases = external.mlqa(source,True,extra=True)
    prior = external.mlqa(original)
    c.check({r.article for r in cases}.isdisjoint(r.article for r in prior) and
            {r.prompt.context for r in cases}.isdisjoint(r.prompt.context for r in prior),
            "overlap with previous test")
    report = score.assess(cases,inputs,predictions,settings)
    a = settings["modes"]["selected"]
    b = settings["modes"]["default"]
    by_length,results = {},{}
    for k in dict.fromkeys(["first","second",b,a]):
        path = out/(k+".json")
        strings = [v["outputs"][k]["answer"] for v in predictions]
        table = [measure.credit(s,row.targets) for s,row in zip(strings,cases,strict=True)]
        results[k] = table
        docs.write(path,{row.key:s for row,s in zip(cases,strings,strict=True)})
        report["scores"][k]["official"] = score.official(script,source,path)
        report["scores"][k]["length"] = float(np.mean([brief.length(t) for t in strings]))
    for preferred in (True,False):
        idx = [i for i,row in enumerate(cases) if brief.short(row)==preferred]
        by_length["one_to_three" if preferred else "other"] = dict(n=len(idx),
                    results={k:measure.mean([v[i] for i in idx]) for k,v in results.items()})
    titles = [v.article for v in cases]
    report["by_length"] = by_length
    report["vs_default"] = score.paired(titles,results[a],results[b])
    report["different"] = sum(r["outputs"][a]["answer"]!=r["outputs"][b]["answer"] for r in predictions)
    docs.write(out/"report.json",report)
    print("comparison",report["vs_default"],flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="command", required=True)
    for name,args in [("run",("binary","original","first","second","questions","vectors","paired",
                              "decision","style","out")),
                      ("evaluate",("source","original","questions","readings","script","out"))]:
        sub = commands.add_parser(name)
        for key in args:
            sub.add_argument(key,type=Path)
    opt = vars(p.parse_args())
    fn = run if opt.pop("command")=="run" else evaluate
    fn(**opt)
