"""Recompute both blind tests and the two matched cell-cut contrasts from local archives."""
import argparse
import json
from pathlib import Path
import numpy as np
from .audit import require
from . import retinal_regions as r


def analyse(root):
    provenance=json.loads((root/"provenance.json").read_text())
    require(provenance["retina"]==r.sha(root/"retina.npz"),"sample checksum")
    eye=np.load(root/"retina.npz")
    images,sites=eye["frames"],eye["sites"]
    question=sites//1280<135
    changed=images[:16]!=images[16:]
    require(not changed[:,question].any() and np.array_equal(eye["question"][:16],eye["question"][16:]),
            "unpaired questions")
    rows=list(map(json.loads,(root/"runs.jsonl").read_text().splitlines()))
    require([(x["n"],x["seed"],x["arm"]) for x in rows]==
            [(n,s,a) for n in (1024,4096,16384) for s in (71,83,97) for a in "ABCD"],"incomplete design")
    print(root.name,"sites",question.sum(),(~question).sum(),"changed",changed.sum())
    values=[]
    for row in rows:
        n,seed,arm=(row[k] for k in ("n","seed","arm"))
        key=f"{n}-{seed}-{arm}.npz"
        require(r.sha(root/key)==row["observations"],"snapshot checksum")
        a=np.load(root/key)
        t=np.load(root.with_name(root.name+"-trace")/key)
        idx=a["retina"]
        visible_question=question[idx]
        diff=changed[:,idx]
        actual=images[16:,idx]
        old,pred=np.split(a["late_response"],2)
        require(abs(r.balanced(actual,pred)-row["checkpoints"]["late"]["transfer"])<1e-12
                and t["flow"].shape==(208,4) and t["matched"].shape==(4,3),"replay")
        cut=row["cut"]
        loss=np.array(cut["cells"])[:2]
        targeted=loss[0]-loss[1]
        control=t["matched"].mean(0)
        adjusted=targeted-(control[0]-control[1])
        v=row["checkpoints"]
        def band(mask):
            return r.balanced(actual[:,mask],pred[:,mask])
        values.append(dict(n=n,seed=seed,arm=arm,initial=row["initial"],groups=row["groups"],
                q=row["q"],permuted=row["permuted"],size=row["chosen"]/n,
                exchanges=row["replacements"],changed_contacts=v["late"]["changed"]/(8*n),
                within=v["late"]["within"],retained=v["disturbed"]["within"],
                selectivity=np.sign(row["contrast"])*row["contrast_new"],
                initial_score=v["initial"]["transfer"],early=v["early"]["transfer"],
                known=v["late"]["known"],transfer=v["late"]["transfer"],after=v["disturbed"]["transfer"],
                question=band(visible_question),listing=band(~visible_question),
                changed=r.balanced(actual[diff],pred[diff]),copied=r.balanced(actual[diff],old[diff]),
                preferred=loss[0],other=loss[1],specific=cut["specific"],adjusted=adjusted,
                overlap=control[2],cooperation=cut["cooperation"]))
    return values


def report(parent):
    one,two=[analyse(parent/name) for name in ("EFR1","EFR1b")]
    for a,b in zip(one,two,strict=True):
        require((a["n"],a["seed"],a["arm"],a["initial"])==
                (b["n"],b["seed"],b["arm"],b["initial"]),"pairing")
    for start in range(0,len(one),4):
        require(len({x["initial"] for x in one[start:start+4]})==1,"arm mismatch")
    for name,group in zip(("EFR1","EFR1b"),(one,two),strict=True):
        print(name)
        keys=list(group[0])[4:]
        print("arm"," ".join(keys))
        for arm in "ABCD":
            rows=[row for row in group if row["arm"]==arm]
            print(arm," ".join(f"{np.mean([v[k] for v in rows]):.5f}" for k in keys))
        print("n seed arm transfer listing changed specific adjusted overlap cooperation")
        for row in group:
            print(row["n"],row["seed"],row["arm"]," ".join(f"{row[k]:.5f}" for k in
                  ("transfer","listing","changed","specific","adjusted","overlap","cooperation")))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    report(cli.parse_args().archive)
