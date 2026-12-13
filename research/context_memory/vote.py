"""Protocol and independent arithmetic for native interval voting."""
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from passage_memory import corpus as c


TICKETS, RESOLUTION = 8192, 2048
BOUND = 17/2048
GRID = {f"{'join' if combine else 'keep'}-{weight}-{int(temp*10)}":
        dict(quarters=weight,temperature=temp,combine=combine)
        for combine in (False,True) for weight in range(5) for temp in (.5,1.,1.5)}
BRIEF = {f"brief-{beta}-{exact}-{int(temp*10)}":
         dict(quarters=2,temperature=temp,combine=False,brevity=beta,exact=exact)
         for beta in (0,1,2) for exact in (0,1,2) for temp in (.5,1.,1.5)}
RULES = {**GRID, **BRIEF}


def run(binary, pairs, keys):
    rules = [RULES[k] for k in keys]
    lines = []
    for first,second in pairs:
        c.check(first.shape == second.shape and first.ndim == 2 and first.shape[1] == 4
                and 0 < len(first) <= 65536,"incompatible currents")
        lines.append(json.dumps(dict(first=first.tolist(),second=second.tolist(),rules=rules),
                                separators=(",",":"),allow_nan=False))
    raw = subprocess.check_output([Path(binary).resolve()],input="\n".join(lines)+"\n",text=True)
    records = list(map(json.loads,raw.splitlines()))
    for r,(a,_) in zip(records,pairs,strict=True):
        n = len(a)
        for group in (r["first"],r["second"]):
            c.check(len(group) == min(32,n*(n+1)//2) == len({(i,j) for i,j,_ in group}),
                    "wrong proposal count")
            c.check(all(0 <= i <= j < n and math.isfinite(v) for i,j,v in group)
                    and group == sorted(group,key=lambda x:(-x[2],x[1],x[0])),"invalid proposals")
        c.check(len(r["votes"]) == len(keys),"lost votes")
        for key,v in zip(keys,r["votes"],strict=True):
            c.check(0 <= v["start"] <= v["end"] < n and 0 <= v["value"] <= 1 << 24 and
                    (v["gap"] is None) == (v["count"] == 1),"invalid choice")
            weight = RULES[key]["quarters"]
            c.check([sum(row) for row in v["units"]] == [2048*(4-weight),2048*weight],
                    "incorrect mass allocation")
    return records


def proposals(record, keys):
    picks = {k:tuple(record[k][0][:2]) for k in ("first","second")}
    picks.update({k:(r["start"],r["end"]) for k,r in zip(keys,record["votes"],strict=True)})
    return picks


def allocation(group, budget, temperature, brevity=0):
    x = np.asarray([float(np.float32(r[2])) for r in group],dtype=np.float64)
    unnorm = np.exp((x-x.max())/temperature)
    if brevity:
        lengths = np.asarray([j-i+1 for i,j,_ in group],dtype=np.float64)
        unnorm /= np.sqrt(lengths) if brevity==1 else lengths
    exact = unnorm*budget/unnorm.sum()
    units = np.floor(exact).astype(np.int64)
    extra = budget-int(units.sum())
    c.check(0 <= extra <= len(group),"bad remainders")
    units[np.argsort(-(exact-units),kind="stable")[:extra]] += 1
    return units,exact


def audit(record, key, actual):
    """Independent enumeration, including recombinations absent from both lists."""
    rule = RULES[key]
    old = set()
    original, units, ideal = [],[],[]
    for name,q,used in zip(("first","second"),(4-rule["quarters"],rule["quarters"]),
                           actual["units"],strict=True):
        group = record[name]
        count,precise = allocation(group,2048*q,rule["temperature"],rule.get("brevity",0))
        c.check(count.tolist() == used,"native vote count mismatch")
        if q:
            old.update((j,i) for i,j,_ in group)
        original.extend((i,j) for i,j,_ in group)
        units.extend(used)
        ideal.extend(precise.tolist())
    c.check(np.max(np.abs(np.subtract(units,ideal))) <= 1+1e-10,"mass error")
    if rule["combine"]:
        pool = sorted((j,i) for i in {v[1] for v in old} for j in {v[0] for v in old} if i <= j)
    else:
        pool = sorted(old)
    end,start = np.array(pool,dtype=np.int64).T
    left,right = np.array(original,dtype=np.int64).T
    shared = np.maximum(0,np.minimum(end[:,None],right)-np.maximum(start[:,None],left)+1)
    sizes = (end-start+1)[:,None]+(right-left+1)
    alpha = rule.get("exact",0)
    equal = (start[:,None] == left) & (end[:,None] == right)
    numerator = (4-alpha)*2*shared + alpha*equal*sizes
    quantized = (RESOLUTION*numerator//(4*sizes))@np.asarray(units,dtype=np.int64)
    continuous = ((1-alpha/4)*2.*shared/sizes+alpha/4*equal)@np.asarray(ideal)/TICKETS
    idx = int(quantized.argmax())
    runner = None if len(pool)==1 else int(quantized[idx]-np.partition(quantized,-2)[-2])
    c.check((actual["end"],actual["start"]) == pool[idx] and int(quantized[idx]) == actual["value"]
            and len(pool) == actual["count"] and runner == actual["gap"],"different integer choice")
    lost = float(continuous.max()-continuous[idx])
    c.check(lost <= BOUND+1e-12,"rounding bound exceeded")
    return dict(loss=lost,other=idx != int(continuous.argmax()),new=pool[idx] not in old)
