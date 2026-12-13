"""Fit one extra circuit to distinguish the recorded source from competing passages."""
import argparse
from hashlib import sha256
from pathlib import Path
import time

from passage_memory import corpus as c, evidence, features as ft
from . import corpus, read


def fit(binary,weights,data,index,out):
    start = time.perf_counter()
    bank = corpus.read(data/"fit-bank.json")
    keys = [c.digest(t) for t in bank]
    c.check(keys==corpus.read(index/"fit-hashes.json"),"wrong bank")
    addresses = {key:i for i,key in enumerate(keys)}
    lessons = corpus.read(data/"lessons.json")
    ranks = corpus.read(index/"fit-ranking.json")
    net = read.Reader(binary,weights,bank,ft.cached(data/"vectors"))
    pairs,labels = [],[]
    for (q,key),rank in zip(lessons,ranks,strict=True):
        c.check(c.digest(q)==rank["query"],"changed question")
        right = addresses[key]
        wrong = [i for i in rank["order"] if i!=right][:7]
        c.check(len(set(wrong))==7,"missing distractors")
        pairs.extend((q,i) for i in [right,*wrong])
        labels.extend([True]+[False]*7)
    entries = []
    for i in range(0,len(pairs),256):
        batch = net.batch(pairs[i:i+256],training=True)
        entries.extend(r["features"] for r in batch)
        print(len(entries),round(time.perf_counter()-start,1),flush=True)
    c.check(len(entries)==8192 and net.count==8192,"incomplete training")
    corpus.write(out/"teaching.json",dict(features=entries,labels=labels))
    learned = evidence.learn(binary,entries,labels)
    audit = read.verify_gate(binary,entries,labels,learned)
    learned["reader"] = sha256((weights/"semantic/reader.pt").read_bytes()).hexdigest()
    corpus.write(out/"source.json",learned)
    corpus.write(out/"training.json",audit)
    print(learned["reader"],audit,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("binary","weights","data","index","out"):
        parser.add_argument(key,type=Path)
    args = parser.parse_args()
    fit(**vars(args))
