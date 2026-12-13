"""Fit without slot annotations or event labels, select by generated development answers."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import time
import torch

from . import data, network

BATCH = 96
EPOCHS = 20
SEED = 3481


def fit(destination,*,corpus=None,reference=False,seed=SEED):
    torch.set_num_threads(3)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    training, dev = corpus if corpus is not None else (data.rows("train"), data.rows("dev"))
    vocabulary = network.lexicon(training)
    if any(w.startswith("Z") and len(w)==6 for w in vocabulary):
        raise ValueError("nonce word in vocabulary")
    dataset,_ = network.tensorize(training,vocabulary,True)
    model = network.Network(len(vocabulary),reference=reference)
    optimizer = torch.optim.AdamW(model.parameters(),lr=.004,weight_decay=.001)
    total = sum(v.numel() for v in model.parameters())
    count = len(training)
    log = []
    top = -1
    if corpus is not None:
        # Match the order even when extra parameters were initialized.
        torch.manual_seed(seed+1)
    print(len(vocabulary),total,[list(t.shape) for t in dataset],flush=True)
    for epoch in range(1,EPOCHS+1):
        start = time.perf_counter()
        model.train()
        losses = []
        for batch in torch.randperm(count).split(BATCH):
            x = tuple(t[batch] for t in dataset)
            optimizer.zero_grad(set_to_none=True)
            loss = model.loss(x)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            optimizer.step()
            losses.append(loss.item())
        model.eval()
        def score(hard):
            predicted = network.predict(model,dev,vocabulary,hard=hard)
            hits = [a==data.words(b.answer) for a,b in zip(predicted,dev,strict=True)]
            return [sum(hits[i::len(data.KINDS)]) for i in range(len(data.KINDS))]
        soft, hard = score(False),score(True)
        item = dict(epoch=epoch,elapsed=time.perf_counter()-start,loss=sum(losses)/len(losses),
                    soft=soft,hard=hard)
        print(epoch,round(item["elapsed"],2),round(item["loss"],4),soft,hard,flush=True)
        log.append(item)
        rank = sum(soft)+sum(hard)
        if rank>top:
            top = rank
            selected = epoch
            frozen = {key:value.detach().tolist() for key,value in model.state_dict().items()}
        if epoch==15:
            optimizer.param_groups[0]["lr"] = .001
    params = dict(vocabulary=vocabulary,weights=frozen,epoch=selected,seed=seed)
    weights = json.dumps(params,separators=(",",":"),allow_nan=False,ensure_ascii=False).encode()
    with (destination/"model.json").open("xb") as file:
        file.write(weights)
    with (destination/"log.json").open("x") as file:
        json.dump(dict(params=total,epochs=log,chosen=selected,sha256=sha256(weights).hexdigest(),
                       torch=str(torch.__version__)),file,indent=2,allow_nan=False)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    fit(parser.parse_args().destination)
