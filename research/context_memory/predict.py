"""Inference on text/question pairs. No reference answers in this interface."""
from functools import lru_cache
from hashlib import sha256
import time

import numpy as np
import torch

from passage_memory import corpus as c, features as ft, native, train
from document_memory import read as old
from . import fit, pairs, reader, vote


def identity(binary, original, first, second):
    return {k:sha256(v.read_bytes()).hexdigest() for k,v in (
        ("binary",binary),("original",original),("first",first/"reader.pt"),
        ("second",second/"reader.pt"),("lex1",first/"training.json"),
        ("lex2",second/"training.json"))}


class Network:
    def __init__(self,binary,original,first,second,encode,paired):
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        c.verify(first/"reader.pt",old.READER_DIGESTS["semantic"])
        self.a,lex = train.restore(first)
        self.b,new_lex = fit.restore(second)
        c.check(self.a.semantic and lex == new_lex,"different lexicons")
        self.identity = identity(binary, original, first, second)
        self.binary = binary
        self.original = original
        self.paired = paired
        self.sequence = lru_cache(maxsize=256)(lambda t:ft.Sequence(t,lex,encode))

    @torch.inference_mode()
    def currents(self, prompt):
        ctx,q = self.sequence(prompt.context), self.sequence(prompt.question)
        c.check(1 <= len(ctx.keys) <= 65536,"invalid context length")
        x,y = pairs.split(self.paired(prompt),ctx,q)
        one = ctx,q,ft.alignment(ctx,q),torch.from_numpy(x),torch.from_numpy(y)
        inputs = reader.batch([one])
        first,_ = self.a(*inputs[:3])
        second,_ = self.b(*inputs)
        return ctx,(first[0].numpy(),second[0].numpy())

    def batch(self,prompts,keys,controls=True,save=None):
        contexts,signals = zip(*(self.currents(p) for p in prompts),strict=True)
        records = vote.run(self.binary,signals,keys)
        if controls:
            baseline = native.select(self.original,[a for a,_ in signals])
            other = native.select(self.original,[b for _,b in signals])
        if save is not None:
            np.savez(save, **{str(i):np.stack(row) for i,row in enumerate(signals)})
        outputs = []
        for i,(prompt,ctx,record) in enumerate(zip(prompts,contexts,records,strict=True)):
            choices = vote.proposals(record,keys)
            if controls:
                for name,r in (("first",baseline[i]),("second",other[i])):
                    c.check(choices[name] == (r["start"],r["end"]) and
                            abs(record[name][0][2]-r["strength"]) < 1e-5,
                            "previous native winner changed")
            spans = {}
            for name,(start,end) in choices.items():
                answer = ctx.cut(start,end)
                left,right = ctx.starts[start],ctx.ends[end]
                c.check(prompt.context[left:right] == answer,"untraceable answer")
                spans[name] = dict(start=left,end=right,answer=answer)
            outputs.append(dict(key=pairs.address(prompt),outputs=spans,record=record))
        return outputs


def infer(net,prompts,keys,folder,block=64):
    start = time.perf_counter()
    results = []
    folder.mkdir()
    for i in range(0,len(prompts),block):
        part = prompts[i:i+block]
        results.extend(net.batch(part,keys,save=folder/f"{i:04d}.npz"))
        if i%256==0 or len(results)==len(prompts):
            print("read",len(results),len(prompts),round(time.perf_counter()-start,2),flush=True)
    return results
