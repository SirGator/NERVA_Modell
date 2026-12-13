"""Run a frozen decision on anonymous text/question pairs. No gold-answer inputs."""
import argparse
from pathlib import Path
import time

from passage_memory import corpus as c, features as ft
from document_memory import corpus as docs
from . import pairs, predict, vote


def settings(path, network):
    spec = docs.read(path)
    c.check(spec["identity"] == network.identity and spec["grid"] == vote.GRID,"changed decoder")
    keys = list(dict.fromkeys(k for k in spec["modes"].values() if k not in ("first","second")))
    return spec["modes"], keys


def verify(rows, keys):
    records = {k:[] for k in keys}
    start = time.perf_counter()
    for i,row in enumerate(rows):
        for key,actual in zip(keys,row["record"]["votes"],strict=True):
            records[key].append(vote.audit(row["record"],key,actual))
        if (i+1)%1024==0:
            print("audit",i+1,round(time.perf_counter()-start,1),flush=True)
    return {k:dict(n=len(results),changed=sum(int(v["other"]) for v in results),
                   recombined=sum(int(v["new"]) for v in results),
                   largest=max(v["loss"] for v in results))
            for k,results in records.items()}


def blind(binary,original,first,second,questions,vectors,paired,decision,out):
    inputs = [c.Input(*row) for row in docs.read(questions)]
    net = predict.Network(binary,original,first,second,ft.cached(vectors),pairs.cached(paired))
    modes,keys = settings(decision,net)
    records = predict.infer(net,inputs,keys,out/"signals")
    docs.write(out/"decisions.json",records)
    controls = verify(records,keys)
    docs.write(out/"audit.json",dict(modes=modes,keys=keys,checks=controls))
    print("verified",len(records),len(controls),flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary","original","first","second","questions","vectors","paired","decision","out"):
        p.add_argument(name,type=Path)
    blind(**vars(p.parse_args()))
