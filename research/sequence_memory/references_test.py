"""Blind tests of learned cross-sentence references and their removal."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path

from . import data, discourse as d, evaluate as ev, transfer


def groups():
    for style,label in enumerate(("narrative","recombined")):
        for explicit in (False,True):
            rows = [d.narrative("test",i,style,explicit) for i in range(384)]
            yield label+("_names" if explicit else ""),rows
    for other in (False,True):
        for explicit in (False,True):
            rows = [row for i in range(192) for row in d.switch(i,other,explicit)]
            yield ("third" if other else "switch")+("_names" if explicit else ""),rows
    for style,label in enumerate(data.STYLES):
        yield label,[data.example("test",i,style) for i in range(384)]
    for label in ("compact","free"):
        yield label,[row for _,form,_,row in transfer.cases() if form==label]


def metrics(label,rows,answers):
    hits = ev.correct(rows,answers)
    if label.startswith(("switch","third")):
        changed = sum(a!=b for a,b in zip(answers[::2],answers[1::2],strict=True))
        both = sum(a and b for a,b in zip(hits[::2],hits[1::2],strict=True))
        return dict(total=len(hits),correct=sum(hits),changed=changed,both=both,unfinished=answers.count(None))
    if label in ("compact","free"):
        return dict(total=len(hits),correct=sum(hits),locations=sum(
            transfer.judge(r,p)["locations"] for r,p in zip(rows,answers,strict=True)),
                    unfinished=answers.count(None),answers=answers)
    return ev.score(rows,answers)


def run(binary,checkpoints,out):
    import torch
    from . import network
    torch.set_num_threads(3)
    binary_digest = sha256(binary.read_bytes()).hexdigest()
    training,_ = d.corpus()
    records = {}
    conditions = list(groups())
    vocab = network.lexicon(training)
    history = {ev.signature(r,vocab) for r in training}
    with gzip.open(out/"traces.jsonl.gz","xt",encoding="utf-8") as file:
        for name,source,mode in [("reference","reference","full"),("disabled","reference","local"),
                                 ("local","local","full")]:
            path = checkpoints/source/"model.json"
            model,digest = ev.load(path)
            ev.check(vocab==model["vocabulary"],"incompatible training vocabulary")
            net = network.Network(len(vocab),reference=source=="reference")
            net.load_state_dict({k:torch.tensor(w) for k,w in model["weights"].items()})
            net.eval()
            scores = {}
            for label,rows in conditions:
                candidate = ev.native(binary,path,rows,mode,model,file,name+"-"+label)
                symbolic = network.predict(net,rows,vocab,mode=mode,hard=True)
                soft = network.predict(net,rows,vocab,mode=mode,hard=False)
                mismatch = [i for i,(a,b) in enumerate(zip(candidate,symbolic,strict=True)) if a!=b]
                scores[label] = dict(native=metrics(label,rows,candidate),soft=metrics(label,rows,soft),
                                     disagreement=mismatch,
                                     fresh=sum(ev.signature(r,vocab) not in history for r in rows))
                print(name,label,scores[label]["native"]["correct"],scores[label]["soft"]["correct"],
                      len(mismatch),flush=True)
            ev.check(ev.load(path)[1]==digest,"changed reader")
            records[name] = dict(model=digest,epoch=model["epoch"],scores=scores)
    ev.check(sha256(binary.read_bytes()).hexdigest()==binary_digest,"changed binary")
    return dict(binary=binary_digest,results=records)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("checkpoints",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    result = run(args.binary.resolve(),args.checkpoints,args.out)
    with (args.out/"report.json").open("x") as f:
        json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
