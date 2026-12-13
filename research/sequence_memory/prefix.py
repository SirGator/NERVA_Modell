"""Intervene on supervision of early events without adding examples or steps."""
import argparse
from pathlib import Path
import random

from . import data, discourse as d


def early(i):
    rng = random.Random(94811+i)
    a,b,p,q,r,*_ = data.names("train",i,offset=8)
    who = [(a,p)]
    if rng.random()<.75:
        who.append((b,q))
        rng.shuffle(who)
    lines = [rng.choice(d.START).format(a=name,b=loc) for name,loc in who]
    if len(who)>1 and rng.random()<.5:
        lines.append(rng.choice(d.MOVE[0]).format(a=b,b=r))
    return data.Example(tuple(lines),rng.choice(d.SINGLE[0]).format(x=a),f"{a} ist in {p}.")


def corpus():
    rows,dev = d.corpus()
    for i in range(6144):
        if (i//6)%4==0:
            rows[i+6144] = early(i)
    return rows,dev


def many(i,n,unaffected=False):
    if n not in (3,6,12,24) or not 0<=i<48:
        raise ValueError("outside fixed test")
    rng = random.Random(88971+n*71+i)
    pool = [data.token(4_000_000+10000*n+100*i+j) for j in range(2*n+2)]
    rng.shuffle(pool)
    actors,places,mid,last = pool[:n],pool[n:2*n],pool[-2],pool[-1]
    history = [rng.choice(d.START).format(a=name,b=loc) for name,loc in zip(actors,places,strict=True)]
    rng.shuffle(history)
    before = rng.choice(d.MOVE[0])
    after = rng.choice([f for f in d.MOVE[0] if f.startswith("{a}")])
    final = after.format(a=rng.choice(("Er","Sie")),b=last)
    target = 2 if unaffected else 0
    question = rng.choice(data.ASK[0]).format(x=actors[target])
    result = []
    for focus in range(2):
        lines = (*history,before.format(a=actors[focus],b=mid),final)
        place = last if focus==target else places[target]
        result.append(data.Example(lines,question,f"{actors[target]} ist in {place}."))
    return result


if __name__=="__main__":
    from . import train
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    train.fit(args.out,corpus=corpus(),reference=True,seed=3491)
