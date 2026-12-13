"""Choose a requested brevity preference, then freeze it before the extra test."""
import argparse
from hashlib import sha256
from pathlib import Path
import numpy as np

from passage_memory import corpus as c, measure
from document_memory import corpus as docs
from . import pairs, vote


def length(text):
    return len(measure.normalize(text).split())


def short(row):
    return 1 <= min(length(t) for t,_ in row.targets) <= 3


def settings(path,decision):
    spec = docs.read(path)
    c.verify(decision,spec["plan"])
    c.check(spec["rules"]==vote.BRIEF and spec["selected"] in vote.BRIEF,"changed short rule")
    return spec["selected"]


def fit(binary,base,dev,out):
    config = docs.read(dev/"decision.json")
    c.verify(binary,config["identity"]["binary"])
    rows = c.read(base,"dev",True)
    prior = docs.read(dev/"decisions.json")
    c.check(len(rows)==len(prior)==977,"incorrect selection data")
    selected = [i for i,row in enumerate(rows) if short(row)]
    checks,outputs = [],[]
    totals = {k:[] for k in vote.BRIEF}
    for path in sorted((dev/"signals").glob("*.npz")):
        offset = int(path.stem)
        with np.load(path,allow_pickle=False) as block:
            group = [i for i in selected if offset <= i < offset+len(block.files)]
            signals = [block[str(i-offset)] for i in group]
        if not signals:
            continue
        answers = vote.run(binary,signals,list(vote.BRIEF))
        for i,rec in zip(group,answers,strict=True):
            row = rows[i]
            c.check(prior[i]["key"]==pairs.address(row.prompt) and
                    all(rec[k]==prior[i]["record"][k] for k in ("first","second")),"different proposals")
            text = row.prompt.context
            positions = c.words(text)
            for key,actual in zip(vote.BRIEF,rec["votes"],strict=True):
                checks.append(vote.audit(rec,key,actual))
                answer = text[positions[actual["start"]][1]:positions[actual["end"]][2]]
                totals[key].append(measure.credit(answer,row.targets))
            outputs.append(dict(i=i,record=rec))
    c.check([r["i"] for r in outputs]==selected,"incomplete settings")
    results = {k:measure.mean(vals) for k,vals in totals.items()}
    key = max(vote.BRIEF,key=lambda k:results[k]["f1"])
    docs.write(out/"teaching.json",outputs)
    docs.write(out/"scores.json",results)
    docs.write(out/"audit.json",dict(n=len(checks),maximum=max(x["loss"] for x in checks)))
    docs.write(out/"brief.json",dict(plan=sha256((dev/"decision.json").read_bytes()).hexdigest(),
                                    rules=vote.BRIEF,selected=key))
    print(len(selected),key,results[key],flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","base","dev","out"):
        p.add_argument(name,type=Path)
    fit(**vars(p.parse_args()))
