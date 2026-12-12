"""E13 post hoc. Swap one visible marker, then test the next unaided choice from that branch.

Re-run the unchanged executable on full screen captures. Only the original
two-window continuation can become the parent of the following comparison.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_audit, grid_audit, grid_score, marker_compare, mixed_audit, mixed_score, stop_birth
from .audit import require
from .lesson import process
from .lesson_score import Replay


def conditions(row):
    """Match the actual example. On error, also omit the example at all three marker settings."""
    require(row["feedback"] and row["feedback"]["text"] in ("p","q"),"missing scheduled marker")
    options = (row["example"],None) if row["example"] else (None,)
    return [(marker,ex) for ex in options for marker in ("p","q","")]


def pair_at(rows,j):
    require(len(rows)==60 and 0<=j<60 and j%5 in (1,3),"not a feedback position")
    pair = rows[j:j+2]
    require(pair[0]["cue"]==pair[1]["cue"]==rows[j-1]["cue"] and
            pair[1]["example"] is None and pair[1]["feedback"] is None,"not an unassisted retry")
    return pair


def packet(rec,texts,decide,observe,cue,marker,example):
    keys = [texts[s] for s in ("",marker,cue,cue+(example or ""))]
    sent,net = Replay.step(rec,decide,observe,keys)
    hint = dict(text=marker) if marker else None
    return dict(cue=cue,feedback=hint,example=example,sent=sent,net=net)


def exact(row,trial):
    require(all(row[k]==trial[k] for k in ("cue","sent","example","net"))
            and grid_score.marker(row["feedback"])==(trial["feedback"] or {}).get("text",""),
            "split trajectory changed")


def outcome(rows):
    return [dict(sent=r["sent"],drive=r["net"]["drive"]) for r in rows]


def compare_at(rec,texts,check,pair,work,source,state,carry,rows,j):
    group = pair_at(rows,j)
    r = group[0]
    tag = r["feedback"]["text"]
    cue = r["cue"]
    variants = []
    actual = None
    sha = journal.fingerprint(source)
    for i,(symbol,example) in enumerate(conditions(r)):
        branch = marker_compare.copy_state(state)
        target = work/f"{j}-{i}.nvm"
        with process(rec.binary,source,"lesson",target,field=pair) as (decide,observe,_):
            trials = [packet(rec,texts,decide,observe,cue,symbol,example),
                      packet(rec,texts,decide,observe,cue,"",None)]
        residual = carry
        for trial in trials:
            residual = check.packet(trial,branch,"lesson",branch.end+1,residual,trial["sent"])
        if symbol==tag and example==r["example"]:
            for previous,trial in zip(group,trials,strict=True):
                exact(previous,trial)
            actual = target,branch,residual
        else:
            target.unlink()
        variants.append(dict(marker=symbol,example=example,choices=outcome(trials)))
    require(sha==journal.fingerprint(source) and actual is not None,"source changed or original missing")
    item = dict(window=j+1,cue=cue,previous=rows[j-1]["sent"],shown=tag,example=r["example"],
                before=sha,variants=variants)
    return actual,item


def measure(task):
    lab,name,pair,rec,texts,parent,work = task
    p = lab/"13/scale"/name/stop_birth.label(*pair)
    info = p/"results.json"
    stats = json.loads(info.read_text())
    source,initial,reference = parent
    model,residual,sha,old,_ = contrast_audit.history(lab,name,pair)
    require(initial==sha==stats["initial"] and reference==old==stats["source"]
            and stats["binary"]==journal.fingerprint(rec.binary) and stats["screens"]==texts
            and (stats["seed"],stats["hidden"],stats["wiring"])==(rec.seed,*pair),"wrong task")
    original = stats["branches"]["M"]
    history = marker_compare.load(p/"M.json.gz",original["trace"])["history"]
    require(grid_audit.examples("M",history)==original["examples"],"wrong treatment")
    check = grid_audit.Numerical(rec.table,rec.binary,rec.files,texts,width=pair[0],wiring=pair[1])
    check.inspect(source,initial,model)
    work.mkdir(parents=True)
    records = []
    for pos in range(0,60,5):
        row = history[pos]
        path = work/f"{pos}.nvm"
        with process(rec.binary,source,"lesson",path,field=pair) as (decide,observe,_):
            first = packet(rec,texts,decide,observe,row["cue"],"",None)
            exact(row,first)
        residual = check.packet(first,model,"lesson",model.end+1,residual,first["sent"])
        if pos:
            source.unlink()
        source = path
        for j in (pos+1,pos+3):
            previous = source
            (source,model,residual),item = compare_at(rec,texts,check,pair,work,source,model,residual,history,j)
            previous.unlink()
            records.append(item)
    check.inspect(source,original["state"],model)
    require(original["state"]==journal.fingerprint(p/"M.nvm") and initial==journal.fingerprint(parent[0]),
            "changed original state")
    source.unlink()
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],source=journal.fingerprint(info),
                initial=initial,final=original["state"],totals=check.totals,records=records)


def contrast(records,mode):
    """In all comparisons the observed outcome is the reference."""
    pairs = []
    for r in records:
        shown,ex = r["shown"],r["example"]
        if mode=="omit_example" and ex is None:
            continue
        alternate = {"swap":("q" if shown=="p" else "p",ex),
                     "blank":("",ex),"omit_example":(shown,None),"neither":("",None)}[mode]
        values = {(v["marker"],v["example"]):v["choices"] for v in r["variants"]}
        require(len(values)==len(r["variants"])==(6 if ex else 3),"incomplete alternatives")
        pairs.append((mixed_audit.expected(r["cue"]),values[shown,ex],values[alternate]))
    def counts(j):
        return dict(drives=sum(a[j]["drive"]!=b[j]["drive"] for _,a,b in pairs),
                    choices=sum(a[j]["sent"]!=b[j]["sent"] for _,a,b in pairs),
                    helps=sum(a[j]["sent"]==k and b[j]["sent"]!=k for k,a,b in pairs),
                    harms=sum(a[j]["sent"]!=k and b[j]["sent"]==k for k,a,b in pairs))
    return dict(count=len(pairs),immediate=counts(0),retry=counts(1))


def summary(rows):
    return {k:contrast(rows,k) for k in ("swap","blank","omit_example","neither")}


def run(lab,dest,jobs):
    require(1<=jobs<=8 and not dest.exists(),"invalid job count or existing output")
    cache = Path("/dev/shm")
    with TemporaryDirectory(dir=cache if cache.is_dir() else None) as temp:
        tasks = []
        for name in mixed_score.NAMES:
            rec,texts,parents = grid_score.inputs(lab,name,Path(temp)/name)
            for pair in reversed(stop_birth.PAIRS):
                work = Path(temp)/name/stop_birth.label(*pair)
                tasks.append((lab,name,pair,rec,texts,parents[pair],work))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(measure,tasks))
    rows = [r for c in cases for r in c["records"]]
    result = dict(post_hoc=True,arm="M",windows=len(rows),variants=sum(len(r["variants"]) for r in rows),
                  overall=summary(rows),by_symbol={k:summary([r for r in rows if r["shown"]==k]) for k in "pq"},
                  cases=cases)
    with dest.open("x") as stream:
        print(journal.compact(result),file=stream)
    print(result["overall"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
