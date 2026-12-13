"""H195. A positive, bounded addition to the local visual contacts of H135."""
import argparse
from collections import Counter
from itertools import permutations
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import boundary_feedback as past, terminal_audit as k
from .audit import require
from .local_pattern import Contacts, D, K, patterns
from .sequence_origin import archive, ORIGINS, raster


class Positive:
    """A trace of a *previous* joint observation. No input carries correctness."""
    def __init__(self, ports=K):
        self.w = np.zeros((ports,D),np.int16)
        self.trace = np.zeros_like(self.w)
        self.eligible = self.effective = 0

    def step(self, active, copied):
        if copied is not None:
            x = np.zeros(D,bool)
            x[active] = True
            w = self.w[copied]
            extra = (self.trace[copied]>0) & x
            basic = np.clip(w+np.where(x,1,-1),0,4)
            self.eligible += int(extra.sum())
            self.effective += int((extra & (basic<4)).sum())
            w[:] = np.minimum(basic+extra,4)
        np.maximum(self.trace-1,0,out=self.trace)
        if copied is not None:
            self.trace[copied,x] = 2


def stream(folder, rows, timing):
    last = previous = None
    for row in rows:
        current = raster(folder,row)
        copied = k.PORTS.index(row["executed"][0]) if row["executed"] else None
        observed = patterns(last,current)
        require(observed==row["net"]["local"]["active"],"archived sensory input")
        if previous is not None:
            require(previous["sent"]==row["executed"] and previous["i"]+1==row["i"],"action order")
            if timing and previous["trial"]!=row["trial"]:
                earlier = past.after_grid(folder,previous)
                yield patterns(last,earlier),copied
                observed,copied = patterns(earlier,current),None
        yield observed,copied
        last,previous = current,row


def replay(folder, rows, control, examples, timing):
    base,variant = Contacts(),Positive()
    copies,changed = [],[]
    for i,(fields,port) in enumerate(stream(folder,rows,timing)):
        base.advance(fields,port)
        variant.step(fields,port)
        require(np.all(variant.w>=base.w) and int(variant.w.max())<=4,"weight bound or dominance")
        if port is not None:
            copies.append(k.PORTS[port])
        changed.append(int(np.count_nonzero((variant.w>0)!=(base.w>0))))
    require(copies==control["copies"] and len(changed)==128+7*timing,"stream coverage")
    before = past.test_contacts(base.w,examples,1)
    after = past.test_contacts(variant.w,examples,1)
    require(before==control["outcomes"]["timing" if timing else "original"],"H193 control")
    return dict(control=before,positive=after,comparison=past.compare(before,after),
                eligible=variant.eligible,effective=variant.effective,windows=len(changed),
                weights=int(np.count_nonzero(variant.w!=base.w)),conducting=changed[-1],
                peak=max(changed),changed_windows=sum(n>0 for n in changed))


def local_response(w,x):
    return int(x.sum())-16*int(np.count_nonzero((w>0)!=x))


def reversal(a,b,gap):
    """One isolated port. A and B label the two sets only in the evaluator."""
    x,y = np.zeros((2,D),bool)
    x[a],y[b] = True,True
    variant = Positive(1)
    control = np.zeros(D,np.int16)
    results = {"base":[],"positive":[]}
    for t,fields in enumerate([a]+[None]*gap+[a]+[b]*4):
        if fields is None:
            variant.step([],None)
            continue
        variant.step(fields,0)
        control = np.clip(control+np.where(x if t<=gap+1 else y,1,-1),0,4)
        if t>=gap+1:
            for name,w in (("base",control),("positive",variant.w[0])):
                results[name].append([local_response(w,x),local_response(w,y)])
    return results


def series(examples,gap):
    records = {a+b:reversal(examples[a],examples[b],gap) for a,b in permutations(examples,2)}
    totals = {}
    for key in ("base","positive"):
        samples = [v[key] for v in records.values()]
        first = Counter(next((j for j,(old,new) in enumerate(s) if j and new>=8 and old<8),None)
                        for s in samples)
        totals[key] = dict(old=[sum(s[j][0]>=8 for s in samples) for j in range(5)],
                           new=[sum(s[j][1]>=8 for s in samples) for j in range(5)],
                           first={str(i):n for i,n in first.items()})
    return dict(records=records,totals=totals,changes=sum(v["base"]!=v["positive"] for v in records.values()))


def measure(directory):
    ref = directory/"setup-H193/feedback.json"
    baseline = k.read(ref)
    root = directory/"H135"
    _,audit,rows = archive(root,"train")
    examples,digest = past.probes(directory/"H136")
    require(baseline["protocol"]=="H193" and baseline["source"]==journal.fingerprint(Path(past.__file__))
            and baseline["H135"]==audit["manifest_sha256"] and baseline["H136"]==digest,"H193 input")
    results = {}
    for label,arm in ORIGINS.items():
        branch = [r for r in rows if r["arm"]==arm]
        results[label] = {}
        for variant in ("original","timing"):
            trial = replay(root/"train",branch,baseline["arms"][label],examples,variant=="timing")
            results[label][variant] = trial
            print(label,variant,trial["control"]["hits"],trial["positive"]["hits"],
                  {k:v for k,v in trial.items() if k not in ("control","positive","comparison")},flush=True)
    paired,expired = series(examples,0),series(examples,2)
    require(len(paired["records"])==len(expired["records"])==650 and
            paired["totals"]["base"]==expired["totals"]["base"],"paired transitions")
    for test in (paired,expired):
        print(test["totals"],test["changes"],flush=True)
    return dict(protocol="H195",reference=journal.fingerprint(ref),source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H195.md")),
                recordings=results,paired=paired,expired=expired)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent==root/"setup-H195"),"preserve archives")
    output.parent.mkdir(exist_ok=True,parents=True)
    data = journal.compact(measure(root))
    with output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(output))
