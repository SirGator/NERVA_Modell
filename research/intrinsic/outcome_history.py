"""H206. Certify lower bounds on mismatches for any reuse of an observed alphabet.

This is an external impossibility check. Neither the target nor a candidate mask
from the proof is supplied to the live system.
"""
import argparse
from collections import defaultdict
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import outcome_separation as source, terminal_audit as k
from .local_pattern import D, patterns
from .sequence_origin import archive, raster


def signatures(images,width):
    signatures = [0]*width
    for bit, image in enumerate(images):
        require(len(image)==len(set(image)) and all(0<=i<width for i in image),"invalid pattern")
        for i in image:
            signatures[i] |= 1<<bit
    return signatures


def pairing(edges):
    """Vertex-disjoint conflicts. The alternating search supplies a cover witness."""
    owner = {}

    def extend(i,marked):
        for j in edges[i]:
            if j in marked:
                continue
            marked.add(j)
            if j not in owner or extend(owner[j],marked):
                owner[j] = i
                return True
        return False

    for i in edges:
        extend(i,set())
    reached = set(edges)-set(owner.values())
    todo = list(reached)
    while todo:
        for j in edges[todo.pop()]:
            require(j in owner,"augmenting path remains")
            if owner[j] not in reached:
                reached.add(owner[j])
                todo.append(owner[j])
    return sorted((i,j) for j,i in owner.items()), reached


def bound(images,target,width=D):
    """If the i-history is contained in the j-history, i cannot conduct alone."""
    code = signatures(images,width)
    x = set(target)
    require(len(target)==len(x) and x<=set(range(width)),"target pattern")
    groups = defaultdict(set)
    for i,v in enumerate(code):
        groups[v].add(i)
    equal = sum(min(len(g & x),len(g-x)) for g in groups.values())
    # Every edge requires an error at i or j. The matching avoids double counting.
    negative = sorted(set(range(width))-x)
    edges = {i:[j for j in negative if code[i]&~code[j]==0] for i in sorted(x)}
    matched,reached = pairing(edges)
    require(len({i for pair in matched for i in pair})==2*len(matched)
            and all(i in x and j not in x and code[i]&~code[j]==0 for i,j in matched),"invalid certificate")
    # Include the upward closure of uncovered positive vertices. This is a
    # mathematical mask, not a claim that the actual dynamics can reach it.
    mask = {j for j in range(width) if any(code[i]&~code[j]==0 for i in reached)}
    require(all(code[i]&~code[j] for i in mask for j in range(width) if j not in mask),
            "witness violates order")
    require(len(mask^x)==len(matched) and equal<=len(matched),"matching and witness disagree")
    return dict(classes=len(groups), missing=sum(code[i]==0 for i in x),
                equal=equal, minimum=len(matched), pairs=matched, witness=sorted(mask),
                upper=source.drive(mask,x), equality_upper=len(x)-16*equal)


def scores(events,goals):
    unique = sorted(set(map(tuple,events)))
    results = {key:bound(unique,goal) for key,goal in goals.items()}
    for key,goal in goals.items():
        control = bound([*unique,goal],goal)
        require(control["minimum"]==0 and control["witness"]==goal,"positive control")
    return dict(windows=len(events), distinct=len(unique), outcomes=results)


def test_images(root):
    _,audit,rows = archive(root,"tests")
    require(len(rows)==audit["windows"]==408,"test windows")
    observed = {"view":[],"reset":[]}
    for i,row in enumerate(rows):
        if row["executed"]!=["ret"]:
            continue
        prev = rows[i-1]
        require(i>0 and prev["sent"]==["ret"] and prev["after"]==row["image"]
                and prev["trial"]==row["trial"] and row["slot"]==prev["slot"]+1,"own effect timing")
        fields = patterns(raster(root/"tests",prev),raster(root/"tests",row))
        require(fields==row["net"]["local"]["active"],"test sensor")
        observed[row["arm"][:-1]].append(fields)
    return observed


def measure(directory):
    ref = directory/"setup-H205/results.json"
    old = k.read(ref)
    require(old["protocol"]=="H205" and old["source"]==journal.fingerprint(Path(source.__file__))
            and old["plan"]==journal.fingerprint(Path(source.__file__).with_name("H205.md")),"H205 provenance")
    goals = {t:old["templates"][t] for t in "XY"}
    pools = {t:{} for t in ("observed","before_reset","with_tests")}
    audits = {}
    for name in ("H199","H203"):
        root = directory/name
        history = old["recordings"][name]
        require(history["audit"]==journal.fingerprint(root/"train/audit.json")
                and history["training"]==journal.fingerprint(root/"train/meta.json"),"training reference")
        tests = test_images(root)
        audits[name] = journal.fingerprint(root/"tests/audit.json")
        for arm in ("view","reset"):
            branch = name+"-"+arm
            events = history["arms"][arm]["own"]
            pools["observed"][branch] = [e["active"] for e in events]
            pools["before_reset"][branch] = [e["after"] for e in events]
            pools["with_tests"][branch] = pools["observed"][branch]+tests[arm]
    summaries = {}
    for label,groups in pools.items():
        groups = dict(groups,pooled=[e for group in groups.values() for e in group])
        summaries[label] = {key:scores(group,goals) for key,group in groups.items()}
        for key,d in summaries[label].items():
            print(label,key,d["windows"],d["distinct"],
                  [(x["classes"],x["missing"],x["equal"],x["minimum"],x["upper"])
                   for x in d["outcomes"].values()])
    return dict(protocol="H206",source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H206.md")),
                H205=journal.fingerprint(ref),tests=audits,summaries=summaries)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent==root/"setup-H206"),"preserve archives")
    data = journal.compact(measure(root))
    output.parent.mkdir(exist_ok=True,parents=True)
    with output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(output))
