"""Cross-fitted evidence responses using two NERVA output neurons."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import subprocess

import numpy as np
import torch

from . import assess, corpus as c, features as ft, integreat, train

PARTS = ("activation","surface","semantic","combined")


def cosine(x,y):
    norm = float(np.linalg.norm(x)*np.linalg.norm(y))
    return float(x@y)/max(norm,1e-8)


def features(ctx,q,record):
    mask = np.array([w.isalnum() for w in q.keys])
    if not mask.any():
        mask[:] = True
    content = [word for word,active in zip(q.keys,mask,strict=True) if active]
    seen = set(ctx.keys)
    overlap = set().union(*ctx.triples)
    triples = [len(t&overlap)/len(t) for t in q.triples if t]
    x = ctx.vectors.numpy().astype(np.float32)
    y = q.vectors.numpy().astype(np.float32)[mask]
    similarity = x@y.T
    nearest = similarity.max(0)
    mean_q = y.mean(0)
    # The best fixed neighbourhood, independently of the chosen answer boundaries.
    windows = [cosine(x[i:i+24].mean(0),mean_q) for i in range(0,len(x),12)]
    local = [i for i,(a,b) in enumerate(zip(ctx.starts,ctx.ends,strict=True))
             if a>=record["start"] and b<=record["end"]]
    c.check(len(local)>0,"no address at chosen span")
    return dict(
        activation=[record["strength"],math.log1p(record["margin"] or 0.)],
        surface=[math.log(len(ctx.keys)),math.log(len(content)),math.log(len(local)),
                 sum(w in seen for w in content)/len(content),sum(triples)/max(len(triples),1),
                 len(set(content)&seen)/len(set(content))],
        semantic=[float(nearest.mean()),float(nearest.min()),float(nearest.max()),max(windows),
                  cosine(x.mean(0),mean_q),cosine(x[local].mean(0),mean_q)])


def values(entry,part):
    if part=="combined":
        return [v for key in PARTS[:-1] for v in entry[key]]
    return entry[part]


def cue(x,mean,scale):
    result = [0]
    for i,(v,m,s) in enumerate(zip(x,mean,scale,strict=True)):
        c.check(all(math.isfinite(a) for a in (v,m,s)) and s>0,"invalid feature")
        z = (v-m)/s
        for j,threshold in enumerate((-1.,0.,1.)):
            if z>=threshold:
                result.append(1+3*i+j)
    return result


def call(binary,command,data):
    request = json.dumps(data,separators=(",",":"),allow_nan=False)+"\n"
    return json.loads(subprocess.check_output([Path(binary).resolve(),command],text=True,input=request))


def learn(binary,entries,labels,part="combined"):
    data = np.array([values(v,part) for v in entries])
    mean,scale = data.mean(0).tolist(),data.std(0).clip(min=1e-7).tolist()
    cues = [cue(x,mean,scale) for x in data]
    rng = random.Random(5234)
    indices = list(range(len(cues)))
    order = [rng.sample(indices,len(indices)) for _ in range(20)]
    result = call(binary,"evidence-fit",dict(inputs=1+3*len(mean),cues=cues,positive=labels,order=order))
    c.check(result["measurements"]==20*len(entries),"incomplete training")
    return dict(part=part,mean=mean,scale=scale,weights=result["weights"])


def predict(binary,entries,gate):
    inputs = [cue(values(row,gate["part"]),gate["mean"],gate["scale"]) for row in entries]
    scores = call(binary,"evidence-test",dict(weights=gate["weights"],cues=inputs))["scores"]
    for raw,ids in zip(scores,inputs,strict=True):
        c.check(abs(raw-sum(gate["weights"][i] for i in ids))<1e-4,"unmatched motor activity")
    return scores


def quality(labels,scores):
    y = np.asarray(labels,dtype=bool)
    s = np.asarray(scores)
    c.check(np.isfinite(s).all() and s.shape==y.shape,"missing gate result")
    t = s>=0
    yes = int((y&t).sum())
    no = int((~y&~t).sum())
    concordance = s[y,None]-s[~y][None,:]
    return dict(supported=int(y.sum()),rejected_correct=no,accepted_correct=yes,
                missed=int(y.sum()-yes),unsupported_accepted=int((~y).sum()-no),
                balanced=float(.5*(yes/y.sum()+no/(~y).sum())),
                auc=float(((concordance>0)+.5*(concordance==0)).mean()),
                retained=int(t.sum()),accepted_supported=float(yes/max(1,t.sum())))


def evaluate(binary,weights,cache,dataset,threshold,out):
    torch.set_num_threads(2)
    items = integreat.read(dataset)
    net,lex = train.restore(weights)
    c.check(net.semantic,"requires frozen semantic inputs")
    prompts = [r[1] for r in items]
    ctxs,signals = assess.currents(net,lex,cache,prompts)
    picked = assess.decisions(binary,signals,ctxs,"full")
    query = ft.Inputs(lex,ft.cached(cache))
    entries = [features(ctx,query.text(prompt.question),result)
               for ctx,prompt,result in zip(ctxs,prompts,picked,strict=True)]
    y = [r[2] for r in items]
    folds = [r[3] for r in items]
    assess.write(out/"measurements.json",dict(identity=[r[0] for r in items],fold=folds,inputs=entries))
    margins = [p["margin"]-threshold for p in picked]
    story = {"always":quality(y,[1.]*len(y)),"margin":quality(y,margins)}
    for part in PARTS:
        held = [None]*len(items)
        for group in range(5):
            fit = [i for i,g in enumerate(folds) if g!=group]
            test = [i for i,g in enumerate(folds) if g==group]
            gate = learn(binary,[entries[i] for i in fit],[y[i] for i in fit],part)
            scores = predict(binary,[entries[i] for i in test],gate)
            for i,score in zip(test,scores,strict=True):
                c.check(held[i] is None,"reused evaluation case")
                held[i] = score
            assess.write(out/f"{part}-{group}.json",gate)
            print(part,group,flush=True)
        c.check(None not in held,"incomplete held-out scores")
        story[part] = quality(y,held)
        assess.write(out/f"{part}-held.json",held)
    assess.write(out/"report.json",dict(results=story,audit=assess.audit(picked),threshold=threshold))
    all_rows = learn(binary,entries,y)
    all_rows["reader"] = sha256((weights/"reader.pt").read_bytes()).hexdigest()
    assess.write(out/"gate.json",all_rows)
    print(json.dumps(story["combined"]),flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","weights","cache","dataset","dev","out"):
        p.add_argument(name,type=Path)
    args = p.parse_args()
    threshold = json.loads(args.dev.read_text())["threshold"]
    evaluate(args.binary,args.weights,args.cache,args.dataset,threshold,args.out)
