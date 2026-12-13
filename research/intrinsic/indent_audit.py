"""H252. Verify the complete guest histories before contrasting verb and layout."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import follow_audit as old, indent_study as lab, role_audit as ref
from . import role_course as course, role_score as score, terminal_audit as k
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster


class Preparation(k.Events):
    ready=None

    def event(self,tag,values,start,end,origin="extern"):
        if tag=="handover" and values[1]==0:
            require(self.ready is not None, "missing two-folder preparation")
            start=max(start,self.ready)
            self.ready=None
        super().event(tag,values,start,end,origin)
        if tag=="restore":
            require(self.ready is None, "overlapping preparation")
            pair=lab.desk.TRANSFER[lab.CASES[values[0]][0]]
            self.ready=course.verify_gestures(self,pair,self.last+550000,end)

    def finish(self):
        require(self.ready is None,"incomplete preparation")
        super().finish()


def batches(root, meta, study, rows, specs, initial):
    folder,start = root/"tests",study["parent"]
    last,peak = meta["clock"],0
    events = Preparation(folder,last)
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
            last,peak = old.verify_run(folder,run,start,end,batch,events,last,peak,spec,typing=lab.typing)
            jobs[save] = pool.submit(ref.validate_batch,root,run,start,end,batch,initial)
            endpoints[save] = end
        for save,job in jobs.items():
            currents[save],changes = job.result()
            evidence.extend(changes)
            print("checked",save,flush=True)
    events.finish()
    require(set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    return dict(endpoints=endpoints,peak_acquisition=peak,currents=currents,source_evidence=evidence)


def canonical(task):
    require(task in range(43,47), "unknown wording")
    return {43:38,44:40,45:38,46:40}[task]


def evaluate(folder, rows, book, glyphs, bands):
    """Reuse the H249 answer rubric on a copy, keeping the actual calibrated line."""
    trial=rows[0]["trial"]
    pair,task=lab.CASES[trial]
    require(len(rows)==17 and all(r["trial"]==r["episode"]==trial and r["slot"]==i and
            r["task"]==(8 if i<9 else task) for i,r in enumerate(rows)), "original task history")
    q=canonical(task)
    view=[dict(r,episode=pair*2,task=8 if i<9 else q) for i,r in enumerate(rows)]
    lines=bands.copy()
    lines[q]=bands[task]
    result=score.evaluate(folder,view,book,glyphs,lines)
    result["previous"]["episode"]=trial
    result.update(episode=trial,task=task,canonical=q,indented=task>=45)
    return result


def compare_pixels(a,b,mask):
    require(a.shape==b.shape==(800,1280) and mask.size==a.size, "screen size")
    changed=a!=b
    binary=(a<=71)!=(b<=71)
    require(not changed[:80].any() and not changed[135:].any(), "change outside question")
    return dict(changed=int(changed.sum()),binary=int(binary.sum()),
                inside=int((binary.ravel() & mask.ravel()).sum()),
                left=[int(np.nonzero(g[80:135]<=71)[1].min()) for g in (a,b)])


def compare(root,rows,mask):
    before=root.parent/"H249"
    _,audit,prior=archive(before,"tests")
    require(audit["arms"]["joined"]["primary"]==8 and len(prior)==272,"H249 comparison")
    pairs=[]
    for j,(index,task) in enumerate(lab.CASES):
        q=canonical(task)
        if task<45:
            candidates=[trial for arm,part,trial,_,second in lab.old.schedule()
                        if arm=="joined" and part//2==index and second==q]
            folder,older=before/"tests",prior
        else:
            candidates=[i for i,item in enumerate(lab.CASES) if item==(index,task-2)]
            folder,older=root/"tests",rows
        i,=candidates
        a,b=older[i*17:i*17+10],rows[j*17:j*17+10]
        for x,y in zip(a[:9],b[:9],strict=True):
            require(all(x[f]==y[f] for f in ("sensor","image","sent","executed","after"))
                    and exact(x["net"],y["net"]),"different history before the question")
        x,y=a[9],b[9]
        require(x["executed"]==y["executed"] and x["task"]==(q if task<45 else task-2)
                and y["task"]==task, "question pairing")
        delta=compare_pixels(raster(folder,x),raster(root/"tests",y),mask)
        pairs.append(dict(trial=j,reference=folder.parent.name,prior=i,task=task,canonical=q,
                          history=9,binding=[r["net"]["binding"] for r in (x,y)],
                          sent=[x["sent"],y["sent"]],**delta))
    return pairs


def verified_screens(folder,rows,bands):
    screens=k.images(folder,rows,bands)
    if screens["matching_task_band"]!=len(rows):
        bad=[r["i"] for r in rows if k.pixels(folder,r["image"])[k.BAND]!=bands[r["task"]]]
        raise ValueError(f"uncalibrated assignment at inputs {bad}")
    return screens


def audit(root):
    folder=root/"tests"
    study=lab.verify(root)
    meta=k.read(folder/"meta.json")
    iso,bands,calibration=lab.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H252","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and iso==study["iso"]
            and meta["setup"]==study["setup"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==lab.sources() and meta["course"]==study["course"]
            and k.read(root.parent/"H249/tests/meta.json")["completed"]<=meta["created"]<=meta["completed"]
            and meta["hashes"]=={key:journal.fingerprint(folder/key) for key in
                ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows=old.history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    specs=list(lab.schedule())
    require(len(rows)==136 and len(meta["runs"])==8 and lab.START==33840 and
            lab.CASES==((0,43),(0,44),(3,44),(3,43),(3,45),(3,46),(0,46),(0,45)) and
            specs==[("joined",i,i,8,q) for i,(_,q) in enumerate(lab.CASES)],"fixed design")
    screens=verified_screens(folder,rows,bands)
    shared,checks=ref.initial(root,study)
    print("verified lesson",flush=True)
    data=batches(root,meta,study,rows,specs,shared)
    camera=k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                                  for g in rows if g["slot"] in (0,9)],task_count=47)
    book=course.lookup_score.reference(root)
    trials=[evaluate(folder,rows[j:j+17],book,checks["glyphs"],bands) for j in range(0,136,17)]
    require(all(t["conflict"] for t in trials),"expected opposed choices")
    group=dict(trials=trials,previous=sum(t["previous"]["primary"] for t in trials),
               **{f:sum(t[f] for t in trials) for f in ("primary","both","first","first_free","verified_start")},
               by_group={label:sum(t["primary"] for t in trials if t["indented"]==flag)
                         for label,flag in (("plain",False),("indented",True))})
    groups={"joined":group}
    listings=score.crossing(groups,root)
    comparisons=compare(root,rows,shared[-1].mask())
    print("compared",group["by_group"],flush=True)
    modules=(course,score,lab,ref,old,k,lab.old,course.lookup_score,course.visual)
    result=dict(protocol="H252",role="tests",windows=len(rows),trials=len(specs),arms=groups,**data,
                comparisons=comparisons,manifest_sha256=journal.fingerprint(folder/"meta.json"),
                source=journal.fingerprint(Path(__file__)),listings=listings,reference=study["reference"],
                reference_audit=journal.fingerprint(root.parent/"H249/tests/audit.json"),
                checks={m.__name__:journal.fingerprint(Path(m.__file__)) for m in modules},
                camera=camera,screens=screens,historical_setup=checks,calibration=calibration,
                primary=group["primary"],both=group["both"],
                peak=k.replay(root,"tests",study,meta,rows),replayed=True)
    require(not (folder/"audit.json").exists(),"preserve prior audit")
    journal.store(folder/"audit.json",result)
    print("verified",len(rows),result["primary"],journal.fingerprint(folder/"audit.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    audit(cli.parse_args().archive.resolve())
