"""H172. Secondary sensitivity analysis on saved observations only, never on a live model."""
import argparse
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import order_probe, variety_study as lab, variety_path, terminal_audit as k
from .dendrite import Dendrites
from .local_check import history
from .long_audit import checked_lines
from .order_replay import memory


def selections(x,z,q,r):
    """Use one identical nonempty set of slots across all 32 lessons and both actions."""
    require(len(x) == len(z) == 192 and x.ndim == 2 and z.ndim == 1, "two blocks")
    trials = []
    for mask in range(1,64):
        slots = [j for j in range(6) if mask & (1 << j)]
        use = np.isin(np.arange(len(z))%6,slots)
        u,v = x[use],z[use]
        n,sx = len(u),u.sum(0)
        # Recompute centering after omission. The identities of the previous images stay fixed.
        direct = (n*u-sx).T @ v
        pooled = n*(u.T@v)-sx*v.sum()
        require(np.array_equal(direct,pooled) and n == 32*len(slots), "observation subset")
        a,b = int((n*q-sx)@direct),int((n*r-sx)@direct)
        trials.append(dict(mask=mask,slots=slots,copy=a,wait=b,ordered=a>b,separated=a>=0>b))
    return trials


def samples(root):
    original = root.parent/"H156"
    meta,first = order_probe.archive(original,"train")
    current = k.read(root/"train/meta.json")
    audit = k.read(root/"train/audit.json")
    require(current["lessons"] == journal.fingerprint(original/"train/meta.json")
            and audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(root/"train/meta.json"),
            "observation provenance")
    second = checked_lines(root/"train/journal.jsonl",current["hashes"]["journal.jsonl"])
    require(journal.fingerprint(original/"start.nvm") == meta["runs"][0]["before"], "previous image")
    _,last,_ = history(original/"start.nvm",lab.lab.build.START)
    x = lab.course.image(last)
    inputs,activity = [],[]
    d = Dendrites()
    for folder,seq,arm,state in ((original/"train",first[:96],"matched","start.nvm"),
                                 (root/"train",second[96:192],"varied","train/states/varied-0.nvm")):
        for i,row in enumerate(seq):
            require(row["slot"] == i%6 and row["arm"] == arm and not row["sent"], "order or action")
            z = np.array(row["net"]["dendritic"]["excitation"],dtype=np.int64)
            inputs.append(x)
            activity.append(z)
            d.advance(x,z,True)
            x = order_probe.view(folder,row)["ordered"]
        require(lab.course.same(d,memory(root/state)), "different full counters")
    return np.stack(inputs),np.stack(activity)


def measure(root):
    x,z = samples(root)
    folder = root/"tests"
    meta,audit = k.read(folder/"meta.json"),k.read(folder/"audit.json")
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"),
            "test identity")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    results = {}
    for cue in "wx":
        p = k.PORTS.index(cue)
        screens,observed = [],[]
        for task in (40,41):
            r, = (r for r in rows if (r["arm"],r["cue"],r["slot"],r["task"]) == ("varied",[cue],0,task))
            screens.append(variety_path.image(folder,r["image"],r["sensor"])[2])
            observed.append(rows[r["i"]+1]["net"]["dendritic"]["current"][p])
        trials = selections(x,z[:,p],*screens)
        require([trials[-1][f] for f in ("copy","wait")] == observed, "full response")
        results[cue] = trials
    return dict(protocol="H172",source=journal.fingerprint(Path(__file__)),results=results,
                tests=journal.fingerprint(folder/"audit.json"),training=journal.fingerprint(root/"train/audit.json"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve recording")
    result = measure(args.archive.resolve())
    journal.store(args.output,result)
    for cue,items in result["results"].items():
        print(cue,[r for r in items if r["ordered"]],sum(t["separated"] for t in items))
