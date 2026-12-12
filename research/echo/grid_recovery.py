"""E13 post hoc. Match free action timing after M with own, cleared and shifted visual effects."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_audit, contrast_compare, grid_audit, grid_compare, grid_score, marker_compare
from . import mixed_score, revision_audit, revision_compare, revision_onset, revision_score, stop_birth, stop_witness
from .audit import require
from .lesson import process
from .spacing_score import relative_arrivals

STEPS = (4,16,60)


def effects(visible):
    """Use one cyclic shift of all 60 actual action effects, irrespective of test boundaries."""
    require(len(visible)==60,"unexpected reference duration")
    return revision_score.shift([r["sent"] for r in visible])


def branch(rec,texts,pair,folder,p,target_hash,data,state,check,view,patterns,arm):
    run = partial(process,field=pair)
    source = p/"M.nvm"
    parent = target_hash
    model = marker_compare.copy_state(state)
    carry = []
    controls = effects(data["free"])
    offset = 0
    tests,records,series = {},[],[]
    for end in STEPS:
        target = folder/f"{arm}-{end}.nvm"
        donor = controls[offset:end] if arm=="Y" else []
        actions = revision_score.free(rec,source,target,run,arm,offset,end,donor,offset=260)
        require(journal.fingerprint(source)==parent,"changed branch parent")
        parent = journal.fingerprint(target)
        reference = data["free"][offset:end]
        require(relative_arrivals(actions)==relative_arrivals(reference),"different noise")
        for trial,actual in zip(actions,reference,strict=True):
            if arm=="V":
                require({k:trial[k] for k in ("sent","noise","net")}==actual,"different V continuation")
            carry = check.packet(trial,model,"free",model.end+1,carry,trial["shown"])
            values = {cue:revision_onset.readout(model,patterns[cue],view.index(cue),rec.table,carry)
                      for cue in "ad"}
            series.append(dict(step=len(series)+1,sent=trial["sent"],shown=trial["shown"],**values))
        stats,blind = grid_score.probe(rec,texts,target,run,260+end)
        check.inspect(target,parent,model)
        tests[str(end)] = contrast_compare.evaluate(check,model,carry,blind,view,stats,grid_compare.GROUPS)
        for k in "ad":
            r = blind[view.index(k)]
            require(series[-1][k]==dict(sent=r["sent"],drive=r["net"]["drive"])
                    and stop_witness.impulses(r,300)==patterns[k],"different unaided readout")
        records.append(dict(step=end,free=actions,blind=blind,sha256=parent))
        source,offset = target,end
    if arm=="V":
        require(data["delayed"]==blind and parent==journal.fingerprint(p/"M-60.nvm"),
                "the original full branch differs")
    rows = [r for record in records for r in record["free"]]
    revision_compare.check_delivery(arm,rows,data["free"])
    trace = folder/f"{arm}.json.gz"
    journal.store(trace,records)
    return dict(tests=tests,series=series,onset=revision_onset.onset(series,"d"),
                changed=sum(r["sent"]!=v["sent"] for r,v in zip(rows,data["free"],strict=True)),
                matched=sum(r["sent"] is not None and r["sent"]==r["shown"] for r in rows),
                trace=journal.fingerprint(trace))


def measure(task):
    lab,name,pair,rec,texts,folder,case = task
    p = lab/"13/scale"/name/stop_birth.label(*pair)
    result = p/"results.json"
    stats = json.loads(result.read_text())
    model,carry,sha,old,_ = contrast_audit.history(lab,name,pair)
    require(journal.fingerprint(result)==case["source"] and stats["initial"]==sha and stats["source"]==old
            and stats["screens"]==texts and stats["binary"]==journal.fingerprint(rec.binary),
            "different experiment or parent")
    b = stats["branches"]["M"]
    data = marker_compare.load(p/"M.json.gz",b["trace"])
    require(grid_audit.examples("M",data["history"])==b["examples"],"incorrect lesson")
    for r in data["history"]:
        carry = revision_onset.advance(model,r,rec.table,"lesson",carry)
    require(not carry,"unexpected residual current after M")
    check = revision_audit.Numerical(rec.table,rec.binary,rec.files,texts,width=pair[0],wiring=pair[1])
    check.inspect(p/"M.nvm",b["state"],model)
    view = grid_audit.probes(rec.seed)
    patterns = {r["cue"]:stop_witness.impulses(r,300) for r in data["blind"] if r["cue"] in "ad"}
    folder.mkdir(parents=True)
    branches = {a:branch(rec,texts,pair,folder,p,b["state"],data,model,check,view,patterns,a)
                for a in revision_score.ARMS}
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],source=case["source"],initial=b["state"],
                before=b["tests"]["0"],branches=branches,totals=check.totals)


def summarize(cases,arm):
    blocks = [c["branches"][arm] for c in cases]
    return dict(tests={t:contrast_compare.total(grid_compare.count(b["tests"][str(t)]) for b in blocks)
                       for t in STEPS},changed=sum(b["changed"] for b in blocks),
                matched=sum(b["matched"] for b in blocks),
                onset={k:Counter(str(b["onset"][k]) for b in blocks) for k in ("first","lasting")})


def run(lab,dest,jobs):
    require(1<=jobs<=8 and not dest.exists(),"invalid job count or existing output")
    anchor = lab/"13/comparison.json"
    comparison = json.loads(anchor.read_text())
    tasks = []
    with TemporaryDirectory() as temp:
        for name in mixed_score.NAMES:
            rec,texts,_ = grid_score.inputs(lab,name,Path(temp)/name)
            for pair in reversed(stop_birth.PAIRS):
                case, = [c for c in comparison["cases"] if (c["seed"],c["hidden"],c["wiring"])==(rec.seed,*pair)]
                folder = dest/name/stop_birth.label(*pair)
                tasks.append((lab,name,pair,rec,texts,folder,case))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(measure,tasks))
    report = dict(post_hoc=True,comparison=journal.fingerprint(anchor),cases=cases,
                  totals=contrast_compare.total(c["totals"] for c in cases),
                  overall={k:summarize(cases,k) for k in revision_score.ARMS})
    journal.store(dest/"results.json",report)
    print(report["totals"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=5)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
