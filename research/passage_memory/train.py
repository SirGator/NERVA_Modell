"""Fit current predictors only on training articles. No test data is read here."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import time

import torch

from . import corpus as c, features as ft, measure, model

SEED, EPOCHS, BATCH = 5231,10,32


def buckets(entries):
    order = sorted(range(len(entries)),key=lambda i:len(entries[i][0].keys))
    return [order[i:i+BATCH] for i in range(0,len(order),BATCH)]


def restore(root):
    metadata = json.loads((root/"training.json").read_text())
    path = root/"reader.pt"
    c.verify(path,metadata["weights"])
    reader = model.Reader(len(metadata["lex"])+2,metadata["semantic"])
    reader.load_state_dict(torch.load(path,weights_only=True,map_location="cpu"))
    return reader.eval(),metadata["lex"]


@torch.inference_mode()
def development(net,rows,inputs):
    net.eval()
    keys = []
    for group in buckets(inputs):
        selected = [inputs[i] for i in group]
        scores = model.all_pairs(*net(*ft.batch(selected,net.semantic)))
        n = scores.shape[-1]
        ids = scores.flatten(1).argmax(-1).tolist()
        for idx,flat in zip(group,ids,strict=True):
            answer = inputs[idx][0].cut(*divmod(flat,n))
            keys.append(measure.credit(answer,rows[idx].targets))
    return measure.mean(keys)


def fit(base,cache,out,semantic):
    torch.set_num_threads(3)
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    rows = c.read(base,"fit",True)
    dev = c.read(base,"dev",True)
    lex = ft.lexicon(rows)
    store = ft.Inputs(lex,ft.cached(cache) if semantic else None)
    examples = [store.pair(r.prompt) for r in rows]
    validate = [store.pair(r.prompt) for r in dev]
    labels = [x[0].label(r.targets[0]) for x,r in zip(examples,rows,strict=True)]
    batches = buckets(examples)
    net = model.Reader(len(lex)+2,semantic)
    count = sum(t.numel() for t in net.parameters())
    print(semantic,len(examples),len(validate),len(lex),count,flush=True)
    opt = torch.optim.AdamW(net.parameters(),lr=.0018,weight_decay=.01)
    best = -1
    log = []
    for epoch in range(1,EPOCHS+1):
        net.train()
        start = time.perf_counter()
        total = 0.
        rng = random.Random(SEED+epoch)
        order = list(range(len(batches)))
        rng.shuffle(order)
        for k,batch_index in enumerate(order):
            group = batches[batch_index]
            items = [examples[i] for i in group]
            answer = torch.tensor([labels[i] for i in group])
            inputs = ft.batch(items,semantic)
            opt.zero_grad(set_to_none=True)
            loss = model.objective(*net(*inputs),answer)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),3.,error_if_nonfinite=True)
            opt.step()
            total += loss.item()*len(group)
            if epoch==1 and k in (0,49,149):
                print("batch",k+1,round(time.perf_counter()-start,2),round(loss.item(),3),flush=True)
        score = development(net,dev,validate)
        if score["f1"]>best:
            chosen = epoch
            best = score["f1"]
            snapshot = {name:t.detach().clone() for name,t in net.state_dict().items()}
        report = dict(epoch=epoch,elapsed=time.perf_counter()-start,loss=total/len(rows),dev=score)
        log.append(report)
        print(json.dumps(report),flush=True)
        if epoch in (6,8):
            opt.param_groups[0]["lr"] *= .5
    with (out/"reader.pt").open("xb") as file:
        torch.save(snapshot,file)
    record = dict(seed=SEED,semantic=semantic,params=count,lex=lex,chosen=chosen,epochs=log,
                  weights=sha256((out/"reader.pt").read_bytes()).hexdigest())
    with (out/"training.json").open("x") as file:
        json.dump(record,file,allow_nan=False,ensure_ascii=False)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","cache","out"):
        p.add_argument(name,type=Path)
    p.add_argument("--semantic",action="store_true")
    args = p.parse_args()
    fit(args.base,args.cache,args.out,args.semantic)
