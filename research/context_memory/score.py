"""Join sealed readings with official labels. Use each question once, including failures."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from passage_memory import corpus as c, measure
from document_memory import corpus as docs
from . import external, pairs


OFFICIAL = "f6631cf51bf47b01e464fff6d3960dde032b5ef6142148b4ac168c3e8fdffe00"


def paired(titles,a,b):
    groups = defaultdict(list)
    for title,x,y in zip(titles,a,b,strict=True):
        groups[title].append(x["f1"]-y["f1"])
    sizes = np.asarray([len(groups[k]) for k in sorted(groups)])
    totals = np.asarray([sum(groups[k]) for k in sorted(groups)])
    indices = np.random.default_rng(8302).integers(len(groups),size=(2000,len(groups)))
    diff = totals[indices].sum(axis=1)/sizes[indices].sum(axis=1)
    return dict(articles=len(groups),difference=float(totals.sum()/sizes.sum()),
                interval=np.quantile(diff,[.025,.975]).tolist(),
                wins=sum(v>0 for scores in groups.values() for v in scores),
                losses=sum(v<0 for scores in groups.values() for v in scores))


def official(script, source, path):
    c.verify(script,OFFICIAL)
    raw = subprocess.check_output([sys.executable,"-B",script,source,path,"de"],text=True)
    return json.loads(raw)


def german(base):
    return [external.Case("g"+str(row.identity),c.article(row.prompt.context),row.prompt,row.targets)
            for row in c.read(base,"test",True)]


def assess(cases,prompts,records,settings,found=False):
    positions = 0
    titles = []
    c.check(len({v.key for v in cases})==len(cases),"duplicate key")
    keys = list(dict.fromkeys(["first","second",*settings["modes"].values()]))
    metrics = {k:[] for k in keys}
    coords = dict.fromkeys(keys,0)
    hits = 0
    for case,(text,q),row in zip(cases,prompts,records,strict=True):
        c.check(row["key"] == pairs.address(c.Input(text,q)) and q == case.prompt.question and
                (found or case.prompt.context==text),"wrong condition")
        hits += text==case.prompt.context
        titles.append(case.article)
        c.check(case.targets,"missing target")
        positions += sum(case.prompt.context[a:a+len(s)]==s for s,a in case.targets)
        for k in keys:
            v = row["outputs"][k]
            a,b = v["start"],v["end"]
            c.check(0<=a<b<=len(text) and text[a:b]==v["answer"],"answer outside source")
            coords[k] += int(text==case.prompt.context and (v["answer"],a) in case.targets)
            metrics[k].append(measure.credit(v["answer"],case.targets))
    scores = {}
    chosen = settings["modes"]["selected"]
    for k in keys:
        changes = sum(row["outputs"][k]["answer"]!=row["outputs"]["first"]["answer"] for row in records)
        scores[k] = dict(**measure.mean(metrics[k]),coordinate=coords[k]/len(cases),
                         changed=changes,vs_first=paired(titles,metrics[k],metrics["first"]))
    return dict(modes=settings["modes"],n=len(cases),annotated=sum(len(v.targets) for v in cases),
                aligned=positions,same_source=hits,scores=scores,
                primary=scores[chosen],vs_second=paired(titles,metrics[chosen],metrics["second"]))


def evaluate(part,base,questions,blind,decision,out,source=None,script=None):
    spec = docs.read(decision)
    settings = docs.read(blind/"audit.json")
    c.check(settings["modes"] == spec["modes"],"changed setting")
    records = docs.read(blind/"decisions.json")
    prompts = docs.read(questions)
    cases = external.mlqa(source,True) if part=="mlqa" else german(base)
    report = assess(cases,prompts,records,settings,found=part=="found")
    if part=="mlqa":
        c.check(source and script,"missing official evaluation file")
        report["official"] = {}
        for k in dict.fromkeys(["first","second",spec["modes"]["selected"]]):
            path = out/(k+".json")
            docs.write(path,{row.key:r["outputs"][k]["answer"]
                             for r,row in zip(records,cases,strict=True)})
            report["official"][k] = official(script,source,path)
    docs.write(out/"report.json",report)
    print(part,report["n"],report["aligned"],report["primary"],flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","questions","blind","decision","out"):
        p.add_argument(name,type=Path)
    p.add_argument("part",choices=("mlqa","test","found"))
    p.add_argument("--source",type=Path)
    p.add_argument("--script",type=Path)
    evaluate(**vars(p.parse_args()))
