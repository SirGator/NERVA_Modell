"""Reproduce every native proposal and decision from saved currents, without an encoder."""
import argparse
from pathlib import Path
import numpy as np

from passage_memory import corpus as c
from document_memory import corpus as docs
from . import vote


def replay(binary, folder):
    records = docs.read(folder/"decisions.json")
    keys = docs.read(folder/"audit.json")["keys"] if (folder/"audit.json").exists() else list(vote.GRID)
    checked = 0
    for path in sorted((folder/"signals").glob("*.npz")):
        c.check(int(path.stem)==checked,"missing current block")
        with np.load(path,allow_pickle=False) as block:
            inputs = [block[str(i)] for i in range(len(block.files))]
        measured = vote.run(binary,inputs,keys)
        prior = [row["record"] for row in records[checked:checked+len(inputs)]]
        c.check(prior==measured,"native reproduction failed")
        checked += len(inputs)
    c.check(checked==len(records)>0,"incomplete replay")
    print(folder.name,checked,checked*len(keys),flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("folders",nargs="+",type=Path)
    args = p.parse_args()
    for path in args.folders:
        replay(args.binary,path)
