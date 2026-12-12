"""H171. Verify local currents and separate product and marginal changes offline."""
import argparse
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import variety_study as lab, variety_predict, terminal_audit as k, duration_replay
from .clause_current import threshold
from .learning_lag import coefficient
from .long_audit import checked_lines
from .order_replay import memory
from .variety_path import image, nz


def changes(a,b):
    """Terms of CheckVariedLesson.koeffizient, all arrays signed int64."""
    require(a.n == b.n and 0 < a.n <= 192, "unequal histories")
    x,z = a.sx-b.sx,a.sz-b.sz
    product = a.n*(a.sxz-b.sxz)
    rest = np.outer(z,b.sx)+np.outer(b.sz,x)+np.outer(z,x)
    require(np.array_equal(coefficient(a)-coefficient(b),product-rest), "coefficient decomposition")
    return product,rest


def contrast(a,b,q,r):
    product,rest = changes(a,b)
    delta = q-r
    observed = a.n*((coefficient(a)-coefficient(b)) @ delta)
    paired,marginal = a.n*(product @ delta),a.n*(rest @ delta)
    require(np.array_equal(observed,paired-marginal), "contrast decomposition")
    return paired,marginal


def measure(root, prediction):
    study = lab.verify(root)
    folder = root/"tests"
    meta,report = (k.read(folder/f) for f in ("meta.json","audit.json"))
    require(meta["study"] == journal.fingerprint(root/"study.json") and report["replayed"]
            and meta["protocol"] == report["protocol"] == "H171"
            and report["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "tests")
    expected = k.read(prediction)
    require(expected == variety_predict.predict(root) and expected["training"] == meta["lessons"],
            "unexpected forecast")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    models,values,grids = {},{},{}
    matches = total = 0
    for i,(run,c) in enumerate(zip(meta["runs"],lab.schedule(),strict=True)):
        batch = rows[i*6:i*6+6]
        duration_replay.validate(c,i,6*i,run,batch)
        old = f"train/states/{c.arm}-0.nvm"
        require(run["old"] == old and run["before"] == journal.fingerprint(root/old), "test origin")
        if c.arm not in models:
            models[c.arm] = memory(root/old)
        d = models[c.arm]
        x = image(folder,batch[0]["image"],batch[0]["sensor"])[2]
        if c.task in grids:
            require(np.array_equal(x,grids[c.task]), "different preview, split before comparing")
        grids[c.task] = x
        currents = np.asarray(batch[1]["net"]["dendritic"]["current"],dtype=np.int64)
        require(np.array_equal(currents,coefficient(d) @ (d.n*x-d.sx)), "measured current")
        values[c.arm,c.cue,c.task] = currents
        matches += int(np.sum(currents == expected["currents"][c.arm][c.task-34]))
        total += len(currents)
    groups = []
    for group in report["quartets"]:
        arm,cue,base = (group[k] for k in ("arm","cue","base"))
        p = k.PORTS.index(cue)
        currents = [int(values[arm,cue,t][p]) for t in range(base,base+4)]
        groups.append(dict(arm=arm,cue=cue,base=base,currents=currents,responses=group["responses"],
                           **threshold(currents)))
    a,b = models["varied"],models["crossed"]
    products,rest = changes(a,b)
    stats = dict(x=nz(a.sx-b.sx),z=nz(a.sz-b.sz),products=nz(products),rest=nz(rest),
                 changed=nz(products-rest))
    comparisons = []
    for task in range(34,42,2):
        v,w = contrast(a,b,grids[task],grids[task+1])
        for cue in "wx":
            def difference(arm):
                return values[arm,cue,task]-values[arm,cue,task+1]
            diff = difference("varied")-difference("crossed")
            require(np.array_equal(v-w,diff), "measured paired contrast")
            p = k.PORTS.index(cue)
            comparisons.append(dict(first=task,cue=cue,paired=int(v[p]),marginal=int(w[p]),
                                    change=int(diff[p])))
    require(len(groups) == 16 and total == 64*29 and study["study"] == "H171", "coverage")
    return dict(protocol="H171",recording=report["manifest_sha256"],audit=journal.fingerprint(folder/"audit.json"),
                prediction=journal.fingerprint(prediction),matches=matches,total=total,changes=stats,
                groups=groups,comparisons=comparisons,source=journal.fingerprint(Path(__file__)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("prediction",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve recording")
    result = measure(args.archive.resolve(),args.prediction)
    journal.store(args.output,result)
    print(result["matches"],result["total"],result["changes"])
    for row in result["groups"]+result["comparisons"]:
        print(row)
