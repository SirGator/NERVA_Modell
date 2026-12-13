"""H219. Does repeated sensory stability leave a selective predictive trace?

Offline only. The local observation is the absence of all 3×3 change
features. No task, key or motor history enters association learning.
"""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import anticipation_study as lab, terminal_audit as k
from .anticipate import features
from .local_pattern import patterns
from .sequence_origin import archive, raster

STAGES = ("through","first_result","later","no_result")
LIMITS = (0,8)


def twice(sets):
    """Bit sets for counters saturated at one and two, per distinct fibre."""
    once, confirmed = set(),set()
    for codes in sets:
        confirmed.update(once.intersection(codes))
        once.update(codes)
    return confirmed


def learn(fields, stable, lag=1, shift=0):
    require(len(fields)==len(stable)+1 and 0<=shift<len(stable) and lag in (0,1),"time alignment")
    inputs = fields[:-1] if lag else fields[1:]
    flags = stable[shift:]+stable[:shift]
    return twice(inputs),twice(x for x,q in zip(inputs,flags,strict=True) if q)


def activity(memory,field):
    familiar,confirmed = memory
    n = len(familiar.intersection(field))
    e = len(confirmed.intersection(field))
    return dict(excite=e,inhibit=n-e)


def fires(response,tolerance):
    return response["excite"]>0 and response["inhibit"]<=tolerance


def stage(i,submission):
    if submission is None:
        return "no_result"
    if i<=submission:
        return "through"
    return "first_result" if i==submission+1 else "later"


def inputs(root,rows,report):
    folder = root/"tests"
    probes,fields = [],{}
    for r in rows:
        if r["role"]!="own":
            continue
        t = report["arms"][r["arm"]]["trials"][r["episode"]]
        require(t["trial"]==r["trial"] and t["task"]==r["task"],"trial reference")
        position = stage(r["i"],t["submissions"][0]["i"] if t["intermediate"] else None)
        current = raster(folder,r)
        if r["sensor"] not in fields:
            fields[r["sensor"]] = frozenset(features(current,"pooled"))
        after = np.frombuffer(k.pixels(folder,r["after"]).translate(k.ATTENUATE),np.uint8)
        changed = patterns(current,after.reshape(800,1280,3).sum(2,dtype=np.int16))
        if r["slot"]<8:
            following = rows[r["i"]+1]
            require(following["image"]==r["after"] and following["net"]["local"]["active"]==changed,
                    "successor mismatch")
        probes.append(dict(i=r["i"],arm=r["arm"],task=r["task"],sensor=r["sensor"],
                           stage=position,stable=not changed,paused=not r["sent"]))
    require(len(probes)==192,"incomplete free windows")
    return probes,fields


def totals(probes,answers,tolerance):
    out = {}
    for arm in lab.TEST:
        group = [r for r in probes if r["arm"]==arm]
        hit = [r for r in group if fires(answers[r["sensor"]],tolerance)]
        out[arm] = dict(n=len(group),active=len(hit),stable=sum(r["stable"] for r in group),
                        correct_stable=sum(r["stable"] for r in hit),pauses=sum(r["paused"] for r in hit),
                        stages={s:[sum(r["stage"]==s for r in hit),
                                   sum(r["stage"]==s for r in group)] for s in STAGES})
    return out


def evaluate(fields,stable,probes,test):
    records = []
    for lag,shift in [(1,j) for j in range(len(stable))]+[(0,0)]:
        memory = learn(fields,stable,lag,shift)
        responses = {s:activity(memory,x) for s,x in test.items()}
        record = dict(lag=lag,shift=shift,familiar=len(memory[0]),confirmed=len(memory[1]),
                      counts={str(t):totals(probes,responses,t) for t in LIMITS})
        if not shift:
            record["responses"] = responses
        records.append(record)
    return records


def measure(root):
    lab.build.verify(root)
    course = lab.course(root)
    _,rows = lab.teaching(root)
    _,_,batch = lab.frozen_course(root)
    flags = [not patterns(a["gray"],b["gray"]) for a,b in zip(batch,batch[1:])]
    require(len(rows)==len(batch)==48 and len(flags)==47,"course coverage")
    fields = [frozenset(g["pooled"]) for g in batch]
    # Check the two-exposure implementation against the stored prediction layer.
    known = {(0,int(code)) for code,n in lab.header(root/"course.nvm")["prediction"]["seen"].items() if n==2}
    require(known==twice(fields[:-1]),"familiarity mismatch")
    _,report,tests = archive(root,"tests")
    probes,test = inputs(root,tests,report)
    return dict(protocol="H219",plan=journal.fingerprint(Path(__file__).with_name("H219.md")),
                source=journal.fingerprint(Path(__file__)),course=course["trace"],
                audit=journal.fingerprint(root/"tests/audit.json"),stable=flags,probes=probes,
                variants=evaluate(fields,flags,probes,test))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    root,output=args.archive.resolve(),args.output.resolve()
    require(root.name=="H217" and not args.output.is_symlink() and not output.exists()
            and output.parent==root.parent/"setup-H219","private output")
    result = measure(root)
    output.parent.mkdir(exist_ok=True)
    with output.open("x") as f:
        f.write(journal.compact(result))
    print(sum(result["stable"]),len(result["variants"]),journal.fingerprint(output))
