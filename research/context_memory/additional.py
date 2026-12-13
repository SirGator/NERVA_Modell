"""Cache representations for the frozen retrieved texts. No answer selection or labels."""
import argparse
from pathlib import Path
import shutil
import numpy as np

from passage_memory import corpus as c, encode
from document_memory import corpus as docs
from . import pairs


def prepare(base, prompts, cache, out):
    encoder = None
    same = different = 0
    for context,q in docs.read(prompts):
        prompt = c.Input(context,q)
        name = pairs.address(prompt)+".npy"
        target = out/name
        if target.is_file():
            known = np.load(target,allow_pickle=False)
            c.check(known.shape == (len(c.words(context))+len(c.words(q)),384) and
                    known.dtype == np.float16 and np.isfinite(known).all(),"bad cached pair")
            continue
        temp = target.with_suffix(".part")
        if (cache/name).is_file():
            shutil.copyfile(cache/name,temp)
            same += 1
        else:
            if encoder is None:
                encoder = encode.Encoder(base/"representation",threads=1)
            with temp.open("wb") as file:
                np.save(file,pairs.paired(encoder,prompt),allow_pickle=False)
            different += 1
        temp.replace(target)
        if (same+different)%500==0:
            print("paired",same,different,flush=True)
    print("prepared",same,different,flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base","prompts","cache","out"):
        p.add_argument(name,type=Path)
    prepare(**vars(p.parse_args()))
