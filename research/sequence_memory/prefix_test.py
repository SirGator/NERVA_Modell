"""Measure changes after adding questions about earlier portions of a story."""
import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path

from . import data, evaluate as ev, prefix, references_test as ref


def groups():
    for n in (3,6,12,24):
        for other in (False,True):
            pairs = [prefix.many(i,n,other) for i in range(48)]
            for a,b in pairs:
                ev.check(a.question==b.question and (a.answer==b.answer)==other,"invalid pair")
                ev.check(a.sentences[:-2]==b.sentences[:-2] and a.sentences[-1]==b.sentences[-1],
                         "not a single focus change")
                before,after = data.words(a.sentences[-2]),data.words(b.sentences[-2])
                ev.check(sum(x!=y for x,y in zip(before,after,strict=True))==1,"wrong edit")
            yield ("third" if other else "switch")+str(n),[r for pair in pairs for r in pair]


def diagnose(path):
    counters = Counter()
    with gzip.open(path,"rt") as file:
        for record in file:
            group,mode,i,request,trace = json.loads(record)
            if group!="reference-third":
                continue
            row = ref.d.switch(i//2,True)[i%2]
            ev.check(mode=="full" and row.request()=={k:v for k,v in request.items() if k!="mode"},
                     "inconsistent third-person query")
            name,_,_,place,_ = data.words(row.answer)
            j, = [j for j,s in enumerate(request["sentences"]) if name in s]
            words = ev.entries(request)
            key,_,enabled,_,value = trace["writes"][j]
            form = request["sentences"][j]
            template = "begins" if form[0]=="Die" else form[1]
            counters[(template,enabled,words[key]==name,words[value]==place,
                      trace["tokens"]==data.words(row.answer) and trace["ended"])] += 1
    ev.check(counters.total()==384,"missing evidence")
    return [dict(form=form,enabled=flag,key=k,value=v,correct=c,count=n)
            for (form,flag,k,v,c),n in sorted(counters.items())]


def run(binary,before,after,old_traces,dest):
    import torch
    from . import network
    torch.set_num_threads(3)
    records = {}
    conditions = list(groups())
    binary_digest = sha256(binary.read_bytes()).hexdigest()
    with gzip.open(dest/"traces.jsonl.gz","xt",encoding="utf-8") as file:
        for name,path in [("before",before),("after",after)]:
            model,digest = ev.load(path)
            vocab = model["vocabulary"]
            net = network.Network(len(vocab),reference=True)
            net.load_state_dict({k:torch.tensor(w) for k,w in model["weights"].items()})
            net.eval()
            scores = {}
            later = list(ref.groups()) if name=="after" else []
            for label,rows in conditions+later:
                pred = ev.native(binary,path,rows,"full",model,file,name+"-"+label)
                alternative = network.predict(net,rows,vocab,hard=True)
                soft = network.predict(net,rows,vocab)
                mismatch = [i for i,(a,b) in enumerate(zip(pred,alternative,strict=True)) if a!=b]
                scores[label] = dict(native=ref.metrics(label,rows,pred),soft=ref.metrics(label,rows,soft),
                                     disagreement=mismatch)
                print(name,label,scores[label]["native"]["correct"],scores[label]["soft"]["correct"],
                      len(mismatch),flush=True)
            ev.check(ev.load(path)[1]==digest,"changed reader")
            records[name] = dict(model=digest,epoch=model["epoch"],scores=scores)
    ev.check(sha256(binary.read_bytes()).hexdigest()==binary_digest,"changed binary")
    return dict(binary=binary_digest,diagnosis=diagnose(old_traces),results=records)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","before","after","old_traces","dest"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    result = run(args.binary.resolve(),args.before,args.after,args.old_traces,args.dest)
    with (args.dest/"report.json").open("x") as file:
        json.dump(result,file,indent=2,ensure_ascii=False,allow_nan=False)
