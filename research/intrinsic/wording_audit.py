"""H271. Audit the typed question, readout, timing and matched histories without controlling the guest."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from multiprocessing import get_context
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import wording_study as lab, edge_audit as edge, margin_audit as prior, shift_audit as base
from . import follow_audit as old, role_audit as ref, terminal_audit as k
from . import role_course as course, role_score as score, indent_audit as baseline
from .folder_lines import image
from .follow_lines import STEP
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import raster

GROUPS=("control","verb","noun","order")
PAIRS=(("Brayx","Ymint"),("Branaxy","Xmint"))
PLAN=((0,43),(0,44),(1,44),(1,43),(0,47),(0,48),(1,48),(1,47),
      (0,49),(0,50),(1,50),(1,49),(0,51),(0,52),(1,52),(1,51))


def target(q):
    require(q in {43,44,47,48,49,50,51,52},"unplanned question")
    return 38 if q%2 else 40


def trial(folder,rows,book,glyphs,bands,refs):
    i=rows[0]["trial"]
    part,task=PLAN[i]
    pair=PAIRS[part]
    require(rows[9]["task"]==task and rows[0]["episode"]==i,"wrong transfer condition")
    q=target(task)
    read=partial(edge.listing,pair=pair,refs=refs,length=len(pair[0]))
    t=score.evaluate_pair(folder,rows,book,glyphs,bands,pair,q,read)
    letters=[edge.prompt_letters(image(folder,r["after"])[1][3*STEP:4*STEP],refs[-1])
             for r in rows[9:] if r["sent"]]
    screen=image(folder,rows[9]["image"])[1]
    columns=[prior.starts(screen[k*STEP:(k+1)*STEP]) for k in (1,2)]
    t.update(canonical=q,spaces=0,indented=False,length=len(pair[0]),letters=letters,
             group=GROUPS[i//4],columns=columns)
    return t


def compare(folder,rows,mask):
    result=[]
    for j in range(4,16):
        i=j%4
        a,b=[rows[t*17:t*17+10] for t in (i,j)]
        require(PLAN[i][0]==PLAN[j][0] and target(a[9]["task"])==target(b[9]["task"]),
                "unpaired wording")
        diff=[x["slot"] for x,y in zip(a[:9],b[:9],strict=True) if x["sensor"]!=y["sensor"]]
        for x,y in zip(a[:min(diff,default=9)],b[:min(diff,default=9)],strict=True):
            require(x["executed"]==y["executed"] and x["sent"]==y["sent"] and
                    exact(x["net"],y["net"]),"divergence before image change")
        left,right=[raster(folder,t[9]) for t in (a,b)]
        raw=left!=right
        delta=(left<=71)!=(right<=71)
        require(raw[80:135].any() and not raw[27:80].any() and not raw[135:].any(),
                "unexpected change outside text and panel")
        signals=[t[9]["net"]["binding"] for t in (a,b)]
        positions=[t[9]["net"]["displacement"] for t in (a,b)]
        result.append(dict(prior=i,trial=j,task=b[9]["task"],changed=int(raw.sum()),
            binary=int(delta.sum()),inside=int((delta.ravel()&mask.ravel()).sum()),
            panel=int(raw[:27].sum()),history_differences=diff,
            same_previous=all(x["executed"]==y["executed"] and x["sent"]==y["sent"]
                              for x,y in zip(a[:9],b[:9],strict=True)),
            binding=signals,same_signals=signals[0]==signals[1],displacement=positions,
            same_locations=positions[0]==positions[1],sent=[t[9]["sent"] for t in (a,b)]))
    return result


def assess(root,rows,bands,glyphs,mask):
    book=course.lookup_score.reference(root)
    refs=edge.references(root,book,glyphs)
    trials=[trial(root/"tests",rows[j:j+17],book,glyphs,bands,refs) for j in range(0,len(rows),17)]
    listings={}
    for t in trials:
        require(t["conflict"],"non-conflicting control")
        if t["previous"]["intermediate"]:
            value=t["previous"]["listing_hash"]
            require(listings.setdefault(t["name"],value)==value,"inconsistent list")
    require(len(set(listings.values()))==len(listings),"list collision")
    counts={group:sum(t["primary"] for t in trials if t["group"]==group) for group in GROUPS}
    return trials,listings,counts,compare(root/"tests",rows,mask)


def batches(root, meta, study, rows, specs, initial, prepare, *, typing=lab.typing, validator=ref.validate_batch):
    folder,start = root/"tests",study["parent"]
    last,peak = meta["clock"],0
    events = base.Preparation(folder,last,prepare)
    endpoints,currents,jobs = {},{},{}
    evidence = []
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("spawn")) as pool:
        for spec,run in zip(specs,meta["runs"],strict=True):
            arm,part,j,_,_ = spec
            save = f"tests/states/{arm}-{part}.nvm"
            require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                     run["before"],run["save"],run["tick"],run["previous"]) ==
                    (j*17,arm,part,arm,17,"course.nvm",start["sha256"],save,lab.START,[]),"checkpoint history")
            end = old.state(root,save,run["after"],lab.START+32*17,run["pending"])
            batch = rows[j*17:(j+1)*17]
            last,peak = old.verify_run(folder,run,start,end,batch,events,last,peak,spec,typing=typing)
            jobs[save] = pool.submit(validator,root,run,start,end,batch,initial)
            endpoints[save] = end
        for save,job in jobs.items():
            currents[save],changes = job.result()
            evidence.extend(changes)
            print("checked",save,flush=True)
    events.finish()
    require(set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    return dict(endpoints=endpoints,peak_acquisition=peak,currents=currents,source_evidence=evidence)


def audit_study(root,protocol,study_module,design,prepare,assess_trials,extra,*,
                gap=32,readout=prior.Readout,additional=(),validator=ref.validate_batch):
    folder=root/"tests"
    study=study_module.verify(root)
    meta=k.read(folder/"meta.json")
    iso,bands,calibration=study_module.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==(protocol,"tests",iso)
            and sorted(meta["devices"])==k.DEVICES and iso==study["iso"]
            and meta["setup"]==study["setup"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==study_module.sources() and meta["course"]==study["course"]
            and (study["gap"],study["radius"])==(gap,64)
            and k.read(root.parent/"H252/tests/meta.json")["completed"]<=meta["created"]<=meta["completed"]
            and meta["hashes"]=={key:journal.fingerprint(folder/key) for key in
                ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows=old.history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    specs=list(study_module.schedule(protocol))
    cases=study_module.CASES[protocol]
    require(len(rows)==17*len(design) and len(meta["runs"])==len(design) and study_module.START==lab.START==33840
            and cases==design and specs==[("joined",i,i,8,q) for i,(_,q) in enumerate(design)],
            "fixed design")
    screens=baseline.verified_screens(folder,rows,bands)
    shared,checks=ref.initial(root,study)
    print("verified lesson",flush=True)
    trials,listings,by_group,comparisons=assess_trials(root,rows,bands,checks["glyphs"],shared[-1].mask())
    print("compared",by_group,flush=True)
    data=batches(root,meta,study,rows,specs,(*shared[:-1],readout(shared[-1])),prepare,
                 typing=study_module.typing,validator=validator)
    camera=k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                                  for g in rows if g["slot"] in (0,9)],task_count=len(study_module.TASKS))
    group=dict(trials=trials,previous=sum(t["previous"]["primary"] for t in trials),
               **{f:sum(t[f] for t in trials) for f in ("primary","both","first","first_free","verified_start")},
               by_group=by_group)
    modules=(course,score,study_module,lab,ref,old,k,baseline,base,base.optical,course.lookup_score,course.visual,*additional)
    result=dict(protocol=protocol,role="tests",windows=len(rows),trials=len(specs),arms={"joined":group},**data,
                comparisons=comparisons,manifest_sha256=journal.fingerprint(folder/"meta.json"),
                source=journal.fingerprint(extra),listings=listings,reference=study["reference"],
                reference_audit=journal.fingerprint(root.parent/"H252/tests/audit.json"),
                shared_code=journal.fingerprint(Path(__file__)),
                checks={m.__name__:journal.fingerprint(Path(m.__file__)) for m in modules},
                camera=camera,screens=screens,historical_setup=checks,calibration=calibration,
                primary=group["primary"],both=group["both"],
                peak=k.replay(root,"tests",study,meta,rows),replayed=True)
    require(not (folder/"audit.json").exists(),"preserve prior audit")
    journal.store(folder/"audit.json",result)
    print("verified",len(rows),result["primary"],journal.fingerprint(folder/"audit.json"))


def audit(root):
    require(root.name=="H271" and lab.PAIRS[root.name]==PAIRS and lab.CASES[root.name]==PLAN,
            "unplanned wording")
    limits=lab.build.header(root/"course.nvm")["binding"]["margins"]
    require(limits==lab.verify(root)["limits"],"calibration provenance")
    audit_study(root,root.name,lab,PLAN,partial(lab.gestures,root.name),assess,Path(__file__),
                readout=partial(prior.Readout,margins=prior.widths(limits)),
                additional=(edge,prior,lab.old,lab.build))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    audit(cli.parse_args().archive.resolve())
