"""Frozen context-only and question-only lexical representations, never a QA model."""
import argparse
from pathlib import Path
import time

import numpy as np

from . import corpus as c

MODEL = "model_qint8_avx512_vnni.onnx"
FILES = {
    MODEL: "783fea82d71a58179b830a4dbd2d58447e640609e98eedf9ffa12622d375a672",
    "tokenizer.json": "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
}
WINDOW, STRIDE = 126, 96


class Encoder:
    def __init__(self, path, threads=3):
        from tokenizers import Tokenizer
        import onnxruntime as rt
        for name,value in FILES.items():
            c.verify(path/name,value)
        self.tokenizer = Tokenizer.from_file(str(path/"tokenizer.json"))
        self.tokenizer.no_truncation()
        self.tokenizer.no_padding()
        opt = rt.SessionOptions()
        opt.intra_op_num_threads = threads
        opt.inter_op_num_threads = 1
        self.session = rt.InferenceSession(str(path/MODEL),sess_options=opt,providers=["CPUExecutionProvider"])
        self.bos, self.eos = self.tokenizer.encode("").ids

    def __call__(self, text):
        data = self.tokenizer.encode(text,add_special_tokens=False)
        ids, spans = data.ids, data.offsets
        n = len(ids)
        c.check(n>0,"empty text")
        vector = np.zeros((n,384),dtype=np.float32)
        count = np.zeros((n,1),dtype=np.float32)
        for start in range(0,n,STRIDE):
            stop = min(start+WINDOW,n)
            x = np.array([[self.bos,*ids[start:stop],self.eos]],dtype=np.int64)
            out, = self.session.run(None,dict(input_ids=x,attention_mask=np.ones_like(x),
                                              token_type_ids=np.zeros_like(x)))
            vector[start:stop] += out[0,1:-1]
            count[start:stop] += 1
            if stop==n:
                break
        c.check(count.min()>=1,"context coverage gap")
        vector /= count
        tokens = c.words(text)
        result = np.zeros((len(tokens),384),dtype=np.float32)
        first = 0
        for i,(_,a,b) in enumerate(tokens):
            while first<n and spans[first][1]<=a:
                first += 1
            last = first
            while last<n and spans[last][0]<b:
                last += 1
            if last>first:
                result[i] = vector[first:last].mean(0)
        # Discard magnitude and round identically during both interactive and batch use.
        result /= np.maximum(1e-8,np.linalg.norm(result,axis=1,keepdims=True))
        c.check(np.isfinite(result).all(),"nonfinite representation")
        return result.astype(np.float16)


def cache(path,text):
    return path/(c.digest(text)+".npy")


def make(base,out):
    encoder = Encoder(base/"representation")
    texts = dict.fromkeys(s for split in ("train","test") for row in c.read(base,split)
                          for s in (row.prompt.context,row.prompt.question))
    out.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    for i,text in enumerate(texts,1):
        path = cache(out,text)
        if path.exists():
            x = np.load(path,allow_pickle=False)
            c.check(x.dtype==np.float16 and x.shape==(len(c.words(text)),384) and
                    np.isfinite(x).all(),"bad cached data")
        else:
            matrix = encoder(text)
            part = path.with_suffix(".part")
            with part.open("xb") as f:
                np.save(f,matrix,allow_pickle=False)
            part.replace(path)
        if i%500==0 or i in (10,100,len(texts)):
            print(i,len(texts),round(time.perf_counter()-t0,2),flush=True)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path)
    p.add_argument("out",type=Path)
    args = p.parse_args()
    make(args.base,args.out)
