"""H255. Independent displacement matches, coupled motor audit and visible outcomes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import follow_audit as old, shift_study as lab, role_audit as ref
from . import role_course as course, role_score as score, terminal_audit as k
from . import indent_audit as baseline, local_displacement as optical
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster


def placements(image,templates,y,x,groups,radius):
    """Enumerate all shifts on full unpacked images without using the native delta lists."""
    require(image.ndim==2 and image.dtype==templates.dtype==np.bool_ and templates.ndim==2
            and radius>=0 and templates.shape[1]==len(y)==len(x),"shift geometry")
    if not groups:
        return []
    matches={i:[] for i in range(len(templates))}
    for group in groups:
        yy,xx=y[group],x[group]
        shifts=np.arange(max(-radius,-int(xx.min())),min(radius,image.shape[1]-1-int(xx.max()))+1)
        window=image[yy[:,None],xx[:,None]+shifts]
        for i in list(matches):
            locations=shifts[np.all(window==templates[i,group,None],axis=0)].tolist()
            if locations:
                matches[i].append(locations)
            else:
                del matches[i]
    return [dict(unit=i,offsets=v) for i,v in matches.items()]


class Readout:
    def __init__(self,lesson):
        sites=np.flatnonzero(lesson.mask())
        self.y,self.x=np.divmod(sites,1280)
        self.groups=optical.partition(self.y,self.x,128)
        self.templates=np.stack([a[sites] for a in lesson.images])
        self.weights=lesson.rows
        require([len(g) for g in self.groups]==[3240,409,27] and
                self.templates.shape==(16,3676),"unexpected H248 observations")

    def locations(self,gray):
        matches=placements(gray<=71,self.templates,self.y,self.x,self.groups,64)
        return dict(gap=128,radius=64,groups=[len(g) for g in self.groups],matches=matches)

    def observe(self,gray,net,learn,connected):
        require(not learn and connected,"unexpected readout state")
        record=self.locations(gray)
        require(net["displacement"]==record,"wrong locations")
        matches=record["matches"]
        active={j for m in matches for j,w in self.weights[m["unit"]].items() if w==2}
        measured=dict(learn=False,connected=True,units=len(self.weights),hits=len(matches),
                      varying=sum(record["groups"]),contacts=sum(map(len,self.weights)),changes=0,
                      confirmed=sum(w==2 for row in self.weights for w in row.values()),
                      fired=sorted(active-{course.P}),quiet=course.P in active)
        require(net["binding"]==measured,"wrong displacement response")
        return measured


class Preparation(k.Events):
    def __init__(self,folder,start,gestures):
        super().__init__(folder,start)
        self.gestures=gestures
        self.ready=None

    def event(self,tag,values,start,end,origin="extern"):
        if tag=="handover" and values[1]==0:
            require(self.ready is not None,"missing preparation")
            start=max(start,self.ready)
            self.ready=None
        super().event(tag,values,start,end,origin)
        if tag=="restore":
            require(self.ready is None,"overlapping preparation")
            when=self.last+550000
            for keys,wait in self.gestures(values[0]):
                self.tap(keys,when,end)
                when=self.last+round(wait*1_000_000)
            self.ready=when

    def finish(self):
        require(self.ready is None,"incomplete preparation")
        super().finish()


def gestures(trial):
    return lab.desk.gestures(lab.desk.TRANSFER[lab.CASES[trial][0]])


def batches(root, meta, study, rows, specs, initial, prepare):
    folder,start = root/"tests",study["parent"]
    last,peak = meta["clock"],0
    events = Preparation(folder,last,prepare)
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


def evaluate(folder,rows,book,glyphs,bands):
    index=rows[0]["trial"]
    pair,task=lab.CASES[index]
    require(len(rows)==17 and all(r["trial"]==r["episode"]==index and r["slot"]==i and
            r["task"]==(8 if i<9 else task) for i,r in enumerate(rows)), "original task history")
    # Use the old answer rubric only after recording, against the new, unmodified text band.
    q=baseline.canonical(lab.canonical(task))
    result=score.evaluate_pair(folder,rows,book,glyphs,bands,lab.desk.TRANSFER[pair],q,course.listing)
    result.update(episode=index,task=task,canonical=q,indented=task>=45,spaces=lab.spaces(task))
    return result


def compare(root,rows,mask):
    folder=root/"tests"
    prior=root.parent/"H252"
    _,audit,older=archive(prior,"tests")
    require(audit["windows"]==136,"wrong H252 cohort")
    output=[]
    for i,(pair,q) in enumerate(lab.CASES):
        # Match every case against the same unindented H255 question as well as H252 when available.
        j,=[index for index,spec in enumerate(lab.CASES) if spec==(pair,lab.canonical(q))]
        a,b=rows[j*17:j*17+10],rows[i*17:i*17+10]
        for x,y in zip(a[:9],b[:9],strict=True):
            require(all(x[f]==y[f] for f in ("image","sensor","sent","executed","after"))
                    and exact(x["net"],y["net"]),"different handover history")
        x,y=a[9],b[9]
        require(x["executed"]==y["executed"],"different preceding key")
        delta=baseline.compare_pixels(raster(folder,x),raster(folder,y),mask)
        original=None
        if q<=46:
            h,=[idx for idx,spec in enumerate(lab.prior.CASES) if spec==(pair,q)]
            require(all(t["sensor"]==u["sensor"] and t["executed"]==u["executed"]
                        for t,u in zip(older[h*17:h*17+10],b,strict=True)), "H252 question mismatch")
            original=h
        output.append(dict(trial=i,prior=j,task=q,spaces=lab.spaces(q),reference="H255",history=9,
                           canonical=baseline.canonical(lab.canonical(q)),original=original,
                           shift=delta["left"][1]-delta["left"][0],
                           binding=[r["net"]["binding"] for r in (x,y)],
                           sent=[x["sent"],y["sent"]],displacement=y["net"]["displacement"],**delta))
    return output


def assess(root,rows,bands,glyphs,mask):
    book=course.lookup_score.reference(root)
    trials=[evaluate(root/"tests",rows[j:j+17],book,glyphs,bands) for j in range(0,len(rows),17)]
    require(all(t["conflict"] for t in trials),"opposed letters")
    listings=score.crossing({"joined":dict(trials=trials)},root)
    by_group={str(n):sum(t["primary"] for t in trials if t["spaces"]==n) for n in range(4)}
    return trials,listings,by_group,compare(root,rows,mask)


def audit_study(root,protocol,study_module,design,prepare,assess_trials,extra,*,
                gap=128,readout=Readout,additional=(),per_protocol=False):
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
    if per_protocol:
        specs=list(study_module.schedule(protocol))
        cases=study_module.CASES[protocol]
    else:
        specs=list(study_module.schedule())
        cases=study_module.CASES
    require(len(rows)==17*len(design) and len(meta["runs"])==len(design) and study_module.START==lab.START==33840
            and cases==design and specs==[("joined",i,i,8,q) for i,(_,q) in enumerate(design)],
            "fixed design")
    screens=baseline.verified_screens(folder,rows,bands)
    shared,checks=ref.initial(root,study)
    print("verified lesson",flush=True)
    trials,listings,by_group,comparisons=assess_trials(root,rows,bands,checks["glyphs"],shared[-1].mask())
    print("compared",by_group,flush=True)
    data=batches(root,meta,study,rows,specs,(*shared[:-1],readout(shared[-1])),prepare)
    camera=k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                                  for g in rows if g["slot"] in (0,9)],task_count=len(study_module.TASKS))
    group=dict(trials=trials,previous=sum(t["previous"]["primary"] for t in trials),
               **{f:sum(t[f] for t in trials) for f in ("primary","both","first","first_free","verified_start")},
               by_group=by_group)
    modules=(course,score,study_module,lab,ref,old,k,baseline,optical,course.lookup_score,course.visual,*additional)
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
    design=((0,43),(3,46),(0,48),(3,49),(0,45),(3,48),(0,50),(3,43),
            (0,47),(3,50),(0,44),(3,45),(0,49),(3,44),(0,46),(3,47))
    audit_study(root,"H255",lab,design,gestures,assess,Path(__file__))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    audit(cli.parse_args().archive.resolve())
