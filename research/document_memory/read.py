"""The only interface that reads candidate text. Queries are (question, address) pairs."""
from functools import lru_cache
import math
from pathlib import Path

import numpy as np
import torch

from passage_memory import corpus as c, evidence, features as ft, native, train

READER_DIGESTS = {
    "own": "86089d075aaa1e00976f1df84855925cd037e6b99f1f8bac36423312915f30b8",
    "semantic": "7146f5d6ba8cf7a9c5973b63b5748783faab082fb6d58222aaa0858b44ac5956",
}


class Reader:
    def __init__(self, binary, weights, texts, encode, kind="semantic", pinned=True):
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        path = Path(weights)/kind
        if pinned:
            c.verify(path/"reader.pt",READER_DIGESTS[kind])
        self.net,lex = train.restore(path)
        c.check(self.net.semantic==(kind=="semantic"),"reader mismatch")
        self.binary = Path(binary).resolve()
        self.texts = texts
        self.count = 0
        encoder = encode if self.net.semantic else None
        self.sequence = lru_cache(maxsize=6144)(lambda t:ft.Sequence(t,lex,encoder))

    @torch.inference_mode()
    def features(self, question, address):
        c.check(type(address) is int and 0<=address<len(self.texts),"bad address")
        source = self.sequence(self.texts[address])
        query = self.sequence(question)
        pair = (source,query,ft.alignment(source,query))
        # A fixed single-example forward pass makes the result independent
        # of which other questions are still active in a parallel search.
        values,_ = self.net(*ft.batch([pair],self.net.semantic))
        self.count += 1
        return source,query,values[0].numpy()

    def batch(self,pairs,gate=None,training=False):
        c.check(gate is None or self.net.semantic, "gate needs semantic vectors")
        c.check(not(training and gate), "teaching and prediction are disjoint")
        results = []
        for start in range(0,len(pairs),64):
            part = pairs[start:start+64]
            signals = [self.features(*p) for p in part]
            picks = native.select(self.binary,[s for _,_,s in signals])
            rows,features = [],[]
            for (_,address),(ctx,q,_),record in zip(part,signals,picks,strict=True):
                result = native.text_choice(ctx,record)
                result.pop("alternative")
                if gate or training:
                    features.append(evidence.features(ctx,q,result))
                rows.append(dict(address=address,**result))
            if gate:
                drives = evidence.predict(self.binary,features,gate)
                for d,row in zip(drives,rows,strict=True):
                    c.check(math.isfinite(d),"invalid support signal")
                    row["drive"] = float(d)
            if training:
                for cue,row in zip(features,rows,strict=True):
                    row["features"] = cue
            results.extend(rows)
        return results


def verify_gate(binary,entries,labels,gate):
    """Reconstruct the normalised local correction from the implementation parameters."""
    data = np.array([evidence.values(v,gate["part"]) for v in entries])
    c.check(len(entries)==8192 and sum(labels)==1024,"wrong training balance")
    c.check(np.allclose(data.mean(0),gate["mean"]) and
            np.allclose(data.std(0).clip(min=1e-7),gate["scale"]),"feature moments changed")
    values = evidence.predict(binary,entries,gate)
    return evidence.quality(labels,values)
