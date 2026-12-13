"""Stratify the byte test by how much of the preceding context occurred in training."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import exp, fsum, log2
from pathlib import Path
from .text_audit import BASE, CORPUS, DEPTH, SPLIT, require


def calculate(train, test, gates, minimum):
    """No training updates. Only build histograms needed by the test prefixes."""
    matched = [0]*len(test)
    prior = [BASE]*len(test)
    pruned = prior.copy()
    last, seen = [0]*len(test), [0]*len(test)
    for d in range(DEPTH+1):
        wanted = {test[i-d:i]:Counter() for i in range(d,len(test))}
        for j in range(d,len(train)):
            freq = wanted.get(train[j-d:j])
            if freq is not None:
                freq[train[j]] += 1
        for i in range(d,len(test)):
            freq = wanted[test[i-d:i]]
            if not freq:
                continue
            n,t,k = freq.total(),len(freq),freq[test[i]]
            idx = (d*32+n.bit_length()-1)*9+t.bit_length()-1
            a = t*exp(gates[idx])
            prior[i] = (k+a*prior[i])/(n+a)
            if n>=minimum:
                pruned[i] = (k+a*pruned[i])/(n+a)
            matched[i],last[i],seen[i] = d,n,k
    buckets = defaultdict(list)
    for i,depth in enumerate(matched):
        key = ("start" if i<DEPTH else "zero_to_three" if depth<4 else "four_to_six" if depth<7
               else "seven_to_nine" if depth<10 else "ten")
        buckets[key].append(i)
    buckets["total"] = range(len(test))
    return {name:dict(count=len(ids), exact_next_seen=sum(seen[i]>0 for i in ids),
                      rare=sum(last[i]<minimum for i in ids),
                      bpb=-fsum(log2(prior[i]) for i in ids)/len(ids),
                      pruned=-fsum(log2(pruned[i]) for i in ids)/len(ids)) for name,ids in buckets.items()}


def audit(folder):
    train, test = ((folder/f"{part}.txt").read_bytes() for part in ("train","test"))
    require(len(train)==SPLIT and sha256(train+test).hexdigest()==CORPUS,"changed corpus")
    full, small = [json.loads((f/"report.json").read_text()) for f in (folder,folder/"bounded")]
    require(full["gates"]==small["gates"],"different training history")
    report = calculate(train,test,full["gates"],small["minimum"])
    for key,source in (("bpb",full),("pruned",small)):
        require(abs(report["total"][key]-source["metrics"]["adaptive"]["bpb"])<1e-9, "loss mismatch")
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    print(json.dumps(audit(parser.parse_args().folder),indent=2,allow_nan=False))
