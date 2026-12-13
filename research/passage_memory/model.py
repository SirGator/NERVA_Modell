"""Learning-side currents and an exhaustive differentiable span objective."""
import math

import torch
from torch import nn
from torch.nn import functional as F

from . import features as ft

HIDDEN = 64
DECAY = math.exp(-1/64)


class Local(nn.Module):
    def __init__(self,radius):
        super().__init__()
        self.norm = nn.LayerNorm(HIDDEN)
        self.conv = nn.Conv1d(HIDDEN,HIDDEN,3,dilation=radius,padding=radius)
        self.dropout = nn.Dropout(.15)

    def forward(self,x,valid):
        features = self.norm(x)*valid
        context = self.conv(features.transpose(1,2)).transpose(1,2)
        return (x+self.dropout(F.gelu(context)))*valid


class Reader(nn.Module):
    def __init__(self,size,semantic):
        super().__init__()
        self.semantic = semantic
        self.word = nn.Embedding(size,24,padding_idx=0)
        self.prefix = nn.Embedding(ft.AFFIX+1,8,padding_idx=0)
        self.suffix = nn.Embedding(ft.AFFIX+1,8,padding_idx=0)
        dim = 40+ft.SHAPE+(384 if semantic else 0)
        self.project = nn.Sequential(nn.Dropout(.18),nn.Linear(dim,HIDDEN),nn.LayerNorm(HIDDEN))
        self.init = Local(1)
        self.pool = nn.Linear(HIDDEN,1)
        self.key = nn.Linear(HIDDEN,32,bias=False)
        self.query = nn.Linear(HIDDEN,32,bias=False)
        self.fuse = nn.Linear(5*HIDDEN+ft.PAIR+3,HIDDEN)
        self.fields = nn.ModuleList(Local(r) for r in (1,2,4,1))
        self.voltage = nn.Sequential(nn.LayerNorm(HIDDEN),nn.Dropout(.15),nn.Linear(HIDDEN,4))
        with torch.no_grad():
            self.voltage[-1].bias[2] = -.45

    def embed(self,tensors):
        ids,shape,dense = tensors
        valid = ids[:,:,0]!=0
        parts = [self.word(ids[:,:,0]),self.prefix(ids[:,:,1]),self.suffix(ids[:,:,2]),2*shape]
        if self.semantic:
            parts.append(16*dense)
        x = self.project(torch.cat(parts,-1))
        return self.init(x,valid.unsqueeze(-1)),valid

    def forward(self,ctx,q,side):
        x,active = self.embed(ctx)
        y,words = self.embed(q)
        dist = (self.key(x)@self.query(y).transpose(1,2))/math.sqrt(32)
        if self.semantic:
            sim = ctx[2]@q[2].transpose(1,2)
            dist = dist+4*sim
        else:
            sim = (x@y.transpose(1,2))/HIDDEN
        dist = dist.masked_fill(~words[:,None,:],-1e4)
        aligned = dist.softmax(-1)@y
        focus = self.pool(y).squeeze(-1).masked_fill(~words,-1e4).softmax(-1)
        subject = (focus[:,None,:]@y).expand_as(x)
        proximity = torch.stack((sim.masked_fill(~words[:,None,:],-1e4).amax(-1),
                                 (sim*focus[:,None,:]).sum(-1),dist.softmax(-1).amax(-1)),dim=-1)
        z = self.fuse(torch.cat((x,aligned,subject,x*aligned,x*subject,side*3,proximity*3),-1))
        for layer in self.fields:
            z = layer(z,active.unsqueeze(-1))
        a,b,raw,h = self.voltage(z).unbind(-1)
        return torch.stack((a,b,.5*torch.tanh(raw),h),-1),active


def all_pairs(currents,valid):
    """Reference score i..j = decay**(j-i)*open[i] + weighted inner sum + close[j]."""
    x,y,c,single = currents.unbind(-1)
    n = x.shape[1]
    pos = torch.arange(n,device=x.device)
    delta = pos[None,:]-pos[:,None]
    decay = torch.exp(-delta.clamp(min=0)/64.)*(delta>=0)
    prefix = c@decay
    scores = (x-prefix)[:,:,None]*decay[None,:,:]+(y+prefix)[:,None,:]
    scores.diagonal(dim1=1,dim2=2).add_(single)
    return scores.masked_fill((delta[None,:,:]<0)|~valid[:,None,:],-1e5)


def objective(currents,valid,gold):
    scores = all_pairs(currents,valid)
    n = scores.shape[-1]
    target = gold[:,0]*n+gold[:,1]
    joint = F.cross_entropy(scores.flatten(1),target)
    left,right = [F.cross_entropy(currents[:,:,i].masked_fill(~valid,-1e5),gold[:,i]) for i in (0,1)]
    pos = torch.arange(n)
    inside = (pos>gold[:,0:1]) & (pos<=gold[:,1:2])
    coverage = F.binary_cross_entropy_with_logits(
        6*currents[:,:,2][valid],inside[valid].float(),pos_weight=currents.new_tensor(6.))
    return joint+.25*(left+right)+.15*coverage
