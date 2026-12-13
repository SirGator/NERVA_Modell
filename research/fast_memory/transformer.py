"""Small CPU-only causal reference. Train from scratch on exactly the M3 bytes."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import time

import torch
from torch import nn
from torch.nn import functional as F
from .text_audit import SPLIT, CORPUS, require

LENGTH, BATCH, WIDTH, HEADS, LAYERS, EPOCHS = 64, 32, 128, 4, 4, 8


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm = nn.LayerNorm(WIDTH)
        self.qkv = nn.Linear(WIDTH, WIDTH*3)
        self.project = nn.Sequential(nn.Linear(WIDTH,WIDTH), nn.Dropout(.1))
        self.ff = nn.Sequential(nn.LayerNorm(WIDTH), nn.Linear(WIDTH,4*WIDTH), nn.GELU(),
                                nn.Linear(4*WIDTH,WIDTH), nn.Dropout(.1))

    def forward(self, x):
        batch, size, _ = x.shape
        q, k, v = self.qkv(self.norm(x)).view(batch,size,3,HEADS,WIDTH//HEADS).permute(2,0,3,1,4)
        y = F.scaled_dot_product_attention(q,k,v,is_causal=True,dropout_p=.1 if self.training else 0.)
        x = x+self.project(y.transpose(1,2).reshape(batch,size,WIDTH))
        return x+self.ff(x)


class Model(nn.Module):
    def __init__(self):
        super().__init__()
        self.symbol = nn.Embedding(257,WIDTH)
        self.position = nn.Embedding(LENGTH,WIDTH)
        self.layers = nn.Sequential(*(Block() for _ in range(LAYERS)), nn.LayerNorm(WIDTH))
        self.out = nn.Linear(WIDTH,256)
        for module in self.modules():
            if isinstance(module,(nn.Linear,nn.Embedding)):
                nn.init.normal_(module.weight,std=.02)
                if isinstance(module,nn.Linear):
                    nn.init.zeros_(module.bias)

    def forward(self, tokens, last=False):
        x = self.symbol(tokens)+self.position(torch.arange(tokens.size(1)))
        x = self.layers(x)
        return self.out(x[:,-1] if last else x)


def training_data(train):
    y = torch.tensor(list(train),dtype=torch.long)
    x = F.pad(y[:-1],(1,0),value=256)
    n = (-len(y)) % LENGTH
    return F.pad(x,(0,n)).view(-1,LENGTH), F.pad(y,(0,n),value=-100).view(-1,LENGTH)


@torch.inference_mode()
def measure(model, test, limit):
    model.eval()
    targets = torch.tensor(list(test),dtype=torch.long)
    logits = [model(torch.tensor([[256]]),last=True)]
    for i in range(1,limit):
        logits.append(model(targets[:i].view(1,-1),last=True))
    windows = targets[:-1].unfold(0,limit,1)
    for batch in windows.split(256):
        logits.append(model(batch,last=True))
    pred = torch.cat(logits)
    require(pred.shape == (len(test),256), "missing test positions")
    losses = F.cross_entropy(pred.double(),targets,reduction="none")/math.log(2)
    return dict(bpb=losses.mean().item(), hits=(pred.argmax(-1)==targets).sum().item(),
                bytes=len(test), blocks=losses.view(10,-1).mean(1).tolist())


def run(folder, dest):
    train, test = ((folder/f"{part}.txt").read_bytes() for part in ("train","test"))
    require(len(train) == SPLIT and hashlib.sha256(train+test).hexdigest() == CORPUS, "incorrect split")
    torch.set_num_threads(4)
    torch.manual_seed(741)
    torch.use_deterministic_algorithms(True)
    model = Model()
    x, y = training_data(train)
    require((y!=-100).sum().item()==len(train), "wrong training length")
    opt = torch.optim.AdamW(model.parameters(),lr=1e-3,betas=(.9,.95),weight_decay=.1)
    steps = math.ceil(len(x)/BATCH)*EPOCHS
    step = 0
    history = []
    torch.set_grad_enabled(True)
    with torch.inference_mode():
        model.eval()
        # The prediction for a prefix must not depend on the following bytes.
        torch.testing.assert_close(model(x[:2,:12]),model(x[:2])[:,:12],atol=2e-6,rtol=1e-5)
    for epoch in range(1,EPOCHS+1):
        start = time.perf_counter()
        model.train()
        train_loss = 0.
        for indices in torch.randperm(len(x)).split(BATCH):
            step += 1
            lr = .001*step/100 if step<=100 else .00055+.00045*math.cos(math.pi*(step-100)/(steps-100))
            opt.param_groups[0]["lr"] = lr
            opt.zero_grad(set_to_none=True)
            out = model(x[indices]).flatten(0,1)
            target = y[indices].flatten()
            loss = F.cross_entropy(out,target)
            train_loss += loss.item()*(target!=-100).sum().item()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
        row = dict(epoch=epoch,elapsed=time.perf_counter()-start,train_bpb=train_loss/len(train)/math.log(2))
        if epoch in (1,EPOCHS):
            torch.save(model.state_dict(),dest/f"epoch-{epoch}.pt")
            row["test"] = {str(n):measure(model,test,n) for n in (10,64)}
        history.append(row)
        print(epoch, row["train_bpb"],row["elapsed"], {n:s["bpb"] for n,s in row.get("test",{}).items()},
              flush=True)
        record = dict(parameters=sum(p.numel() for p in model.parameters()),version=str(torch.__version__),
                      history=history)
        file = dest/f"epoch-{epoch}.json"
        with file.open("x") as handle:
            json.dump(record,handle,indent=2,allow_nan=False)
    require(step == steps, "wrong optimizer step count")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    run(args.corpus,args.output)
