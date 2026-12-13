"""Measure learning only additional word embeddings with frozen shared computation."""
import argparse
import gzip
import json
from pathlib import Path
import random

import torch

from . import data,adapt,evaluate as ev


def meaning(split, i, swapped=False):
    a,b,item,_,p,q,r,s,t,*_ = data.names(split,i,offset=2)
    rng = random.Random(data.SEEDS[split]*107+i)
    form = i%2 if split=="new_test" else 0
    before = [rng.choice(data.MOVE[form]).format(a=a,b=p),
              rng.choice(data.TAKE[form]).format(a=a,b=item),
              rng.choice(data.MOVE[form]).format(a=a,b=q)]
    before.insert(rng.randrange(4),rng.choice(data.MOVE[form]).format(a=b,b=r))
    after = [rng.choice(data.MOVE[form]).format(a=a,b=t)]
    after.insert(rng.randrange(2),rng.choice(data.MOVE[form]).format(a=b,b=s))
    question = rng.choice(data.ASK[form]).format(x="der "+item)
    pair = []
    for verb,value in zip(("behält","hinterlegt"),(q,t) if swapped else (t,q),strict=True):
        sentence = f"{a} {verb} den {item}."
        pair.append(data.Example(tuple(before+[sentence]+after),question,f"Der {item} ist in {value}."))
    return pair


def paired(rows, predictions):
    scores = ev.correct(rows,predictions)
    return dict(correct=sum(scores), total=len(rows), both=sum(a and b for a,b in zip(scores[::2],scores[1::2])),
                changed=sum(a!=b for a,b in zip(predictions[::2],predictions[1::2])),unfinished=predictions.count(None))


def evaluate(binary, checkpoint, dest):
    torch.set_num_threads(3)
    base,digest = ev.load(checkpoint)
    vocab = base["vocabulary"]
    lessons = [data.example("new_train",i,2) for i in range(192)]
    tests = [data.example("new_test",i,2) for i in range(384)]
    known = [data.example("new_test",i,0) for i in range(384)]
    twins = [r for i in range(96) for r in meaning("new_test",i)]
    reverse = [r for i in range(96) for r in meaning("new_test",i,True)]
    for left,right in zip(twins[::2],twins[1::2]):
        ev.check(ev.signature(left,vocab)==ev.signature(right,vocab) and left.answer!=right.answer,
                 "unmatched meanings")
    results = {}
    weights = {}
    conditions = {"expressions-"+str(n):lessons[:n] for n in (12,48,192)}
    for flip in (False,True):
        for n in (2,4,12):
            conditions[("reversed-" if flip else "meaning-")+str(n)] = [
                r for i in range(n) for r in meaning("new_train",i,flip)]
    # Finish and fix every adaptation before scoring any test example.
    for name,rows in conditions.items():
        trained,loss = adapt.fit(base,rows)
        output = dest/(name+".json")
        adapt.save(output,trained)
        ev.check({k:v for k,v in trained.items() if k!="extension"}==base,"base parameters changed")
        weights[name] = dict(digest=ev.load(output)[1],words=list(trained["extension"]),loss=loss)
    with (dest/"training.json").open("x") as f:
        json.dump(weights,f,indent=2,ensure_ascii=False,allow_nan=False)
    with gzip.open(dest/"traces.jsonl.gz","xt",encoding="utf-8") as file:
        def inference(model,modelpath,cases,name,verify=False):
            pred = ev.native(binary,modelpath,cases,"full",model,file,name)
            if verify:
                alternative = adapt.predict(model,cases)
                ev.check(pred==alternative,"tensor and simulation disagree")
            return pred
        retained = inference(base,checkpoint,known,"baseline-familiar",True)
        old = inference(base,checkpoint,tests,"baseline-expressions",True)
        ref = inference(base,checkpoint,twins,"baseline-meaning",True)
        results["baseline"] = dict(known=ev.score(known,retained),expressions=ev.score(tests,old),
                                   meaning=paired(twins,ref))
        for name in conditions:
            path = dest/(name+".json")
            model,checksum = ev.load(path)
            items = set(model["extension"])
            ev.check(checksum==weights[name]["digest"],"changed patch")
            ev.check(all(items.isdisjoint(ev.entries(row.request())) for row in known),"overlap in retention")
            replay = inference(model,path,known,name+"-retention")
            ev.check(replay==retained,"changed previous answer")
            record = dict(retention=ev.score(known,replay),word_count=len(items))
            if name.startswith("expressions"):
                pred = inference(model,path,tests,name,True)
                record["answers"] = ev.score(tests,pred)
            else:
                pred = inference(model,path,twins,name,True)
                record["answers"] = paired(twins,pred)
                record["swapped_answers"] = paired(reverse,pred)
            results[name] = record
            print(name,len(items),record["answers"],flush=True)
    return dict(model=digest,results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("checkpoint",type=Path)
    parser.add_argument("destination",type=Path)
    args = parser.parse_args()
    data_out = evaluate(args.binary.resolve(),args.checkpoint,args.destination)
    with (args.destination/"report.json").open("x") as f:
        json.dump(data_out,f,indent=2,allow_nan=False)
