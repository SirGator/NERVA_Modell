"""A second four-current reader. It sees both separate and question-conditioned words."""
import math

import torch
from torch import nn
from torch.nn import functional as F

from passage_memory import features as ft, model
from . import pairs


WIDTH = model.HIDDEN
RADII = (5,21,65)


def regions(values, valid, radii=RADII):
    """Previous and subsequent active words, excluding the current position."""
    n = values.shape[1]
    units = torch.cat((values*valid,valid.float()),dim=-1)
    prefix = F.pad(units.cumsum(1),(0,0,1,0))
    i = torch.arange(n,device=values.device)
    blocks = []
    for r in radii:
        left = prefix[:,:-1]-prefix[:,(i-r).clamp(min=0)]
        right = prefix[:,(i+1+r).clamp(max=n)]-prefix[:,1:]
        for v in (left,right):
            blocks.append(v[:,:,:-1]/v[:,:, -1:].clamp(min=1))
    return torch.cat(blocks,dim=-1)*valid


class Exchange(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm = nn.LayerNorm(WIDTH)
        self.message = nn.Linear(WIDTH,48)
        self.gate = nn.Linear(WIDTH,WIDTH)
        self.update = nn.Linear(24*2*len(RADII),WIDTH)
        self.dropout = nn.Dropout(.18)

    def forward(self,x,valid):
        norm = self.norm(x)
        msg, strength = self.message(norm).chunk(2,-1)
        context = regions(msg*torch.sigmoid(strength),valid)
        change = self.update(context)*torch.sigmoid(self.gate(norm))
        return (x+self.dropout(change))*valid


class Reader(nn.Module):
    def __init__(self,size):
        super().__init__()
        self.word = nn.Embedding(size,24,padding_idx=0)
        self.first = nn.Embedding(ft.AFFIX+1,8,padding_idx=0)
        self.last = nn.Embedding(ft.AFFIX+1,8,padding_idx=0)
        self.word_project = nn.Linear(40+ft.SHAPE,WIDTH)
        self.represent = nn.Linear(384,WIDTH,bias=False)
        self.difference = nn.Linear(384,WIDTH,bias=False)
        self.incoming = nn.Dropout(.18)
        self.norm = nn.LayerNorm(WIDTH)
        self.local = model.Local(1)
        self.key = nn.Linear(WIDTH,32,bias=False)
        self.query = nn.Linear(WIDTH,32,bias=False)
        self.pool = nn.Linear(WIDTH,1)
        self.fuse = nn.Linear(6*WIDTH+ft.PAIR+6,WIDTH)
        self.layers = nn.ModuleList([
            model.Local(1),model.Local(2),Exchange(),model.Local(4),model.Local(1)])
        self.voltage = nn.Sequential(nn.LayerNorm(WIDTH),nn.Dropout(.15),nn.Linear(WIDTH,4))
        with torch.no_grad():
            self.voltage[-1].bias[2] = -.45

    def embed(self, features, paired):
        ids, shape, raw = features
        active = ids[:,:,0]!=0
        parts = torch.cat((self.word(ids[:,:,0]),self.first(ids[:,:,1]),
                           self.last(ids[:,:,2]),2*shape),dim=-1)
        # Shared lexical identity and the change evoked by the paired window
        # are projected through independent weights.
        state = self.word_project(self.incoming(parts))
        state = state + self.represent(self.incoming(16*raw))
        state = state + self.difference(self.incoming(24*(paired-raw)))
        return self.local(self.norm(state),active.unsqueeze(-1)),active

    def forward(self,ctx,q,side,paired_ctx,paired_q):
        x,active = self.embed(ctx,paired_ctx)
        y,words = self.embed(q,paired_q)
        raw = ctx[2]@q[2].transpose(1,2)
        joint = paired_ctx@paired_q.transpose(1,2)
        logits = self.key(x)@self.query(y).transpose(1,2)/math.sqrt(32) + 2.5*(raw+joint)
        logits = logits.masked_fill(~words[:,None,:],-1e4)
        match = logits.softmax(-1)
        aligned = match@y
        ask = self.pool(y).squeeze(-1).masked_fill(~words,-1e4).softmax(-1)
        subject = (ask[:,None,:]@y).expand_as(x)
        # Each query word also distributes its activity over the text.
        reverse = logits.masked_fill(~active[:,:,None],-1e4).softmax(1)
        salience = (reverse*ask[:,None,:]).sum(-1)
        topic = (salience[:,None,:]@x).expand_as(x)
        marker = torch.stack((raw.masked_fill(~words[:,None,:],-1e4).amax(-1),
                              joint.masked_fill(~words[:,None,:],-1e4).amax(-1),
                              (raw*ask[:,None,:]).sum(-1),
                              (joint*ask[:,None,:]).sum(-1),match.amax(-1),
                              torch.log1p(salience*active.sum(1,keepdim=True))),-1)
        z = self.fuse(torch.cat((x,aligned,subject,x*aligned,x*subject,x*topic,side*3,marker*3),-1))
        for layer in self.layers:
            z = layer(z,active.unsqueeze(-1))
        a,b,raw,h = self.voltage(z).unbind(-1)
        return torch.stack((a,b,.5*torch.tanh(raw),h),-1),active


def item(store, paired, prompt):
    context, question, side = store.pair(prompt)
    x,y = pairs.split(paired(prompt),context,question)
    return context,question,side,torch.from_numpy(x),torch.from_numpy(y)


def batch(items):
    pad = torch.nn.utils.rnn.pad_sequence
    return (*ft.batch([v[:3] for v in items],True),
            pad([v[3] for v in items],batch_first=True).float(),
            pad([v[4] for v in items],batch_first=True).float())
