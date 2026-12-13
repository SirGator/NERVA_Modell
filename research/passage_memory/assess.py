"""Frozen evaluation of all GermanQuAD questions and three intervention controls."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import statistics

import numpy as np
import torch

from . import corpus as c, features as ft, measure, native, train


def write(path,data):
    with path.open("x",encoding="utf-8") as file:
        json.dump(data,file,ensure_ascii=False,allow_nan=False,indent=2)


def rotated(rows):
    by_text = defaultdict(list)
    for i,r in enumerate(rows):
        by_text[r.prompt.context].append(i)
    pairs = []
    for group in by_text.values():
        group.sort(key=lambda i:rows[i].identity)
        for i,j in zip(group,group[1:]+group[:1],strict=True):
            if rows[i].prompt.question!=rows[j].prompt.question:
                pairs.append((i,j))
    return pairs


def simple(prompt):
    tokens = c.words(prompt.context)
    keys = [w.casefold() for w,_,_ in tokens]
    counts = Counter(keys)
    query = {w.casefold() for w,_,_ in c.words(prompt.question) if w.isalnum()}
    parts = []
    first = 0
    for i,(w,_,b) in enumerate(tokens):
        after = prompt.context[b:tokens[i+1][1]] if i+1<len(tokens) else ""
        if w in (".","!","?") or "\n" in after or i+1==len(tokens):
            common = query & set(keys[first:i+1])
            score = sum(math.log((len(tokens)+1)/counts[x]) for x in sorted(common))
            parts.append((score/(i+1-first)**.5,first,i))
            first = i+1
    _,a,b = max(parts,key=lambda x:x[0])
    return {"first":prompt.context[tokens[0][1]:tokens[min(5,len(tokens)-1)][2]],
            "sentence":prompt.context[tokens[a][1]:tokens[b][2]]}


def summarize(rows,strings):
    return measure.mean([measure.credit(text,row.targets) for row,text in zip(rows,strings,strict=True)])


@torch.inference_mode()
def currents(net,lex,cache,prompts):
    inputs = ft.Inputs(lex,ft.cached(cache) if net.semantic else None)
    pairs = [inputs.pair(p) for p in prompts]
    values = [None]*len(pairs)
    for group in train.buckets(pairs):
        batch = [pairs[i] for i in group]
        scores,_ = net(*ft.batch(batch,net.semantic))
        for i,x in zip(group,scores.numpy(),strict=True):
            values[i] = x[:len(pairs[i][0].keys)].copy()
    return [p[0] for p in pairs],values


def decisions(binary,signals,ctxs,mode):
    choices = []
    for i in range(0,len(signals),64):
        records = native.select(binary,signals[i:i+64],mode)
        for ctx,row,choice in zip(ctxs[i:i+64],signals[i:i+64],records,strict=True):
            item = native.text_choice(ctx,choice)
            item.update(native.compare(row,mode,choice))
            choices.append(item)
    return choices


def audit(results):
    return dict(count=len(results),disagreement=sum(not r["same"] for r in results),
                max_score_error=max(r["absolute_error"] for r in results),
                max_gap_error=max(r["gap_error"] for r in results))


def calibration(dev_choices):
    return statistics.median(x["margin"] for x in dev_choices)


def selective(rows,choices,threshold):
    groups = {}
    for retain in (True,False):
        subset = [(r,choice["answer"]) for r,choice in zip(rows,choices,strict=True)
                  if (choice["margin"]>=threshold)==retain]
        groups["high" if retain else "low"] = dict(n=len(subset),**(
            summarize(*zip(*subset,strict=True)) if subset else {}))
    return dict(threshold=threshold,**groups)


def paired_articles(rows,left,right):
    by_article = defaultdict(list)
    for row,a,b in zip(rows,left,right,strict=True):
        diff = measure.credit(a,row.targets)["f1"]-measure.credit(b,row.targets)["f1"]
        by_article[c.article(row.prompt.context)].append(diff)
    groups = [by_article[key] for key in sorted(by_article)]
    sums = np.array([sum(values) for values in groups])
    count = np.array([len(values) for values in groups])
    resampled = np.random.default_rng(5232).integers(len(groups),size=(2000,len(groups)))
    differences = sums[resampled].sum(1)/count[resampled].sum(1)
    return dict(articles=len(groups),difference=float(sums.sum()/count.sum()),
                percentile95=np.percentile(differences,[2.5,97.5]).tolist())


def evaluate(binary,base,cache,weights,out):
    torch.set_num_threads(3)
    binary_hash = sha256(binary.read_bytes()).hexdigest()
    dev = c.read(base,"dev",True)
    test = c.read(base,"test")
    expected = {name:sha256((weights/name/"reader.pt").read_bytes()).hexdigest()
                for name in ("own","semantic")}
    config = dict(binary=binary_hash,readers=expected)
    write(out/"frozen.json",config)
    predictions = {}
    thresholds = {}
    provenance = {}
    # Commit to every threshold and every predicted span without reading any test targets.
    for name in ("own","semantic"):
        net,lex = train.restore(weights/name)
        ctxs,values = currents(net,lex,cache,[r.prompt for r in dev])
        calibrated = decisions(binary,values,ctxs,"full")
        thresholds[name] = calibration(calibrated)
        provenance[name] = dict(development=summarize(dev,[r["answer"] for r in calibrated]),
                                audit=audit(calibrated),threshold=thresholds[name])
        write(out/(name+"-development.json"),provenance[name])
        print(name,"development",provenance[name],flush=True)
        ctxs,values = currents(net,lex,cache,[r.prompt for r in test])
        offsets = np.cumsum([0]+[len(a) for a in values])
        with (out/(name+".npz")).open("xb") as file:
            np.savez(file,offsets=offsets,currents=np.concatenate(values),
                     identity=np.asarray([r.identity for r in test]))
        predictions[name] = {}
        for mode in ("full","no_inner","word"):
            result = decisions(binary,values,ctxs,mode)
            predictions[name][mode] = result
            write(out/(name+"-"+mode+".json"),result)
            print(name,mode,audit(result),flush=True)
    simple_answers = [simple(r.prompt) for r in test]
    write(out/"baselines.json",simple_answers)
    rows = c.read(base,"test",True)
    c.check(len(rows)==2204 and all((a.identity,a.prompt)==(b.identity,b.prompt)
            for a,b in zip(rows,test,strict=True)),"shifted official test")
    c.check(not {r.prompt.context for r in rows} & {r.prompt.context for r in c.read(base,"train")},
            "training passage in test")
    offsets_wrong = sum(r.prompt.context[i:i+len(text)]!=text for r in rows for text,i in r.targets)
    pairs = rotated(rows)
    record = dict(inputs=config,questions=len(rows),passages=len({r.prompt.context for r in rows}),
                  references=sum(len(r.targets) for r in rows),offset_mismatches=offsets_wrong,
                  development=provenance,baselines={k:summarize(rows,[r[k] for r in simple_answers])
                                                     for k in ("first","sentence")},readers={})
    for name,methods in predictions.items():
        scores = {}
        for key,preds in methods.items():
            texts = [p["answer"] for p in preds]
            for r,p in zip(rows,preds,strict=True):
                c.check(r.prompt.context[p["start"]:p["end"]]==p["answer"],"answer outside passage")
            scores[key] = dict(**summarize(rows,texts),audit=audit(preds))
        full = methods["full"]
        held = [rows[i] for i,j in pairs]
        old = [full[i]["answer"] for i,j in pairs]
        switched = [full[j]["answer"] for i,j in pairs]
        scores["rotated"] = dict(n=len(pairs),matched=summarize(held,old),
                                 changed=sum(x!=y for x,y in zip(old,switched,strict=True)),
                                 mismatched=summarize(held,switched))
        scores["selective"] = selective(rows,full,thresholds[name])
        record["readers"][name] = scores
        c.verify(weights/name/"reader.pt",expected[name])
    record["semantic_minus_own"] = paired_articles(rows,*(
        [p["answer"] for p in predictions[label]["full"]] for label in ("semantic","own")))
    c.verify(binary,binary_hash)
    write(out/"report.json",record)
    print(record["semantic_minus_own"])


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","base","cache","weights","out"):
        p.add_argument(name,type=Path)
    args = p.parse_args()
    evaluate(args.binary.resolve(),args.base,args.cache,args.weights,args.out)
