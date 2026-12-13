"""Fit only on the GermanQuAD learning articles. Atomic epoch checkpoints support restart."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import time

import torch

from passage_memory import corpus as c, features as ft, measure, model, train
from document_memory import corpus as docs
from . import pairs, reader


SEED, EPOCHS = 8301, 10


def restore(root):
    metadata = docs.read(root/"training.json")
    path = root/"reader.pt"
    c.verify(path,metadata["weights"])
    net = reader.Reader(len(metadata["lex"])+2)
    net.load_state_dict(torch.load(path,weights_only=True,map_location="cpu"))
    return net.eval(),metadata["lex"]


@torch.inference_mode()
def development(net,rows,examples):
    net.eval()
    credits = []
    for group in train.buckets(examples):
        batch = [examples[i] for i in group]
        scores = model.all_pairs(*net(*reader.batch(batch)))
        best = scores.flatten(1).argmax(-1).tolist()
        n = scores.shape[-1]
        for i,k in zip(group,best,strict=True):
            text = examples[i][0].cut(*divmod(k,n))
            credits.append(measure.credit(text,rows[i].targets))
    c.check(len(credits) == len(rows) == 977,"incomplete development")
    return measure.mean(credits)


def commit(path, data):
    tmp = path.with_suffix(".part")
    torch.save(data,tmp)
    tmp.replace(path)


def fit(base, vectors, combined, out):
    torch.set_num_threads(3)
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    rows = c.read(base,"fit",True)
    dev = c.read(base,"dev",True)
    c.check(len(rows) == 10541 and len(dev)==977,"wrong split")
    lex = ft.lexicon(rows)
    store = ft.Inputs(lex,ft.cached(vectors))
    paired = pairs.cached(combined)
    print("preparing",len(rows),len(dev),flush=True)
    examples = [reader.item(store,paired,r.prompt) for r in rows]
    validate = [reader.item(store,paired,r.prompt) for r in dev]
    labels = [x[0].label(r.targets[0]) for x,r in zip(examples,rows,strict=True)]
    batches = train.buckets(examples)
    net = reader.Reader(len(lex)+2)
    count = sum(t.numel() for t in net.parameters())
    print("parameters",count,flush=True)
    opt = torch.optim.AdamW(net.parameters(),lr=.0016,weight_decay=.01)
    log = []
    checkpoint = out/"state.pt"
    control = c.digest(json.dumps([SEED, count, lex, [v.identity for v in rows]]))
    if checkpoint.exists():
        state = torch.load(checkpoint,weights_only=True,map_location="cpu")
        c.check(state["control"] == control,"different training state")
        log, snapshot = state["log"],state["best"]
        net.load_state_dict(state["network"])
        opt.load_state_dict(state["optimizer"])
        torch.set_rng_state(state["rng"])
        print("resume",len(log),flush=True)
    for epoch in range(len(log)+1,EPOCHS+1):
        net.train()
        start = time.perf_counter()
        total = 0.
        order = list(range(len(batches)))
        random.Random(SEED+epoch).shuffle(order)
        for k,batch_index in enumerate(order):
            group = batches[batch_index]
            items = [examples[i] for i in group]
            answer = torch.tensor([labels[i] for i in group])
            opt.zero_grad(set_to_none=True)
            loss = model.objective(*net(*reader.batch(items)),answer)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(),3.,error_if_nonfinite=True)
            opt.step()
            total += loss.item()*len(group)
            if k in (0,99,199,299):
                print(epoch,k+1,round(time.perf_counter()-start,1),round(total,3),flush=True)
        score = development(net,dev,validate)
        if not log or score["f1"] > max(x["dev"]["f1"] for x in log):
            snapshot = {name:t.detach().clone() for name,t in net.state_dict().items()}
        report = dict(epoch=epoch,elapsed=time.perf_counter()-start,loss=total/len(rows),dev=score)
        log.append(report)
        if epoch in (6,8):
            opt.param_groups[0]["lr"] *= .5
        commit(checkpoint,dict(control=control,log=log,best=snapshot,network=net.state_dict(),
                               optimizer=opt.state_dict(),rng=torch.get_rng_state()))
        print(json.dumps(report),flush=True)
    commit(out/"reader.pt",snapshot)
    chosen = max(log,key=lambda x:x["dev"]["f1"])["epoch"]
    record = dict(seed=SEED,params=count,lex=lex,chosen=chosen,epochs=log,
                  weights=sha256((out/"reader.pt").read_bytes()).hexdigest())
    docs.write(out/"training.json",record)
    print("chosen",chosen,record["weights"],flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","vectors","combined","out"):
        p.add_argument(name,type=Path)
    fit(**vars(p.parse_args()))
