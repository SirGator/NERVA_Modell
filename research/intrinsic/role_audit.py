"""H249. Verify passive instruction, variable-site contacts, old pathways and every guest choice."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import anticipation_study, folder_audit as base, folder_build, follow_audit as old
from . import located_trace as spatial, required_audit as ref, role_course as course
from . import role_score as score, role_study as lab, terminal_audit as k
from .field_audit import Persistent
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .sequence_origin import raster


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
            pair=lab.desk.TRANSFER[(values[0]%8)//2]
            self.ready=course.verify_gestures(self,pair,self.last+550000,end)

    def finish(self):
        require(self.ready is None,"incomplete preparation")
        super().finish()


def initial(root, study):
    before,training=root.parent/"H242",root.parent/"H248"
    origin=k.read(before/"study.json")
    prior=k.read(training/"study.json")
    meta,checks=course.setup(training)
    summary=k.read(training/"course.json")
    require(summary["setup"]==checks and prior["reference"]==journal.fingerprint(before/"study.json")
            and prior["baseline"]==origin["parent"] and
            prior["baseline"]["sha256"]==journal.fingerprint(training/"start.nvm") and
            study["parent"]==old.state(root,"course.nvm",study["parent"]["sha256"],lab.START,[]),
            "initial state")
    _,layer,_,learned,quiet,saved,weights=base.initial(before,origin)
    saved["required"]=anticipation_study.header(before/"course.nvm")["required"]
    ref.lesson(before,saved["required"])
    check=course.Check()
    lesson=old.history.checked_lines(training/"course.jsonl",summary["trace"])
    require(len(lesson)==48,"training coverage")
    optical=old.live_contacts.LivePathway()
    optical.model,optical.last,optical.spikes=old.live_contacts.history(training/"start.nvm",lab.build.START)
    for i,r in enumerate(lesson):
        entry=meta["entries"][(i//3)%8]
        stage=course.FRAMES[i%3]
        require((r["i"],r["image"],r["t"])==(i,entry[stage],entry[stage+"_at"])
                and k.pixels(training/"train",r["sensor"])==
                k.pixels(training/"setup",r["image"]).translate(k.ATTENUATE),"teaching raster")
        gray=raster(training/"train",r)
        local=optical.sample(gray,[],learn=False)
        net=r["net"]
        require(net["local"]==dict(local,coupled=True) and net["prediction"]["optical"]==
                base.effect_range.response(optical.model.on,local["active"],"dual"),"visual change")
        check.observe(gray,net,True,False)
    check.verify(root/"course.nvm")
    old.live_contacts.check_state(root/"course.nvm",lab.START,optical)
    model,gray,_=old.live_contacts.history(root/"course.nvm",lab.START)
    header=anticipation_study.header(root/"course.nvm")
    require(all(header[f]==saved[f] for f in ("source","required","prediction")) and
            header["successor"]["weights"]==saved["successor"]["weights"], "legacy learning changed")
    for f in ("traces","successor","binding"):
        saved[f]=header[f]
    return (spatial.fields(gray),layer,model,learned,quiet,saved,weights,check), checks


def validate_batch(root,run,start,end,rows,initial):
    grid,layer,model,learned,quiet,saved,weights,check=initial
    old.check_field(root,run,rows,True)
    source=folder_build.Source(saved["source"])
    shared=[frozenset(row) for row in saved["required"]["shared"]]
    counts=saved["required"]["counts"]
    connected=run["arm"]=="joined"
    trace=Persistent(grid)
    trace.trace.quiet=saved["traces"]["quiet"]
    require(trace.snapshot()==saved["traces"],"unexpected initial trace")
    sustained=saved["successor"]["sustained"]
    evidence=[]
    for r in rows:
        gray=raster(root/"tests",r)
        net,copied=r["net"],bool(r["executed"])
        fields=spatial.fields(gray)
        projected,step=trace.advance(fields,bool(net["local"]["active"]),copied)
        require(step==net["trace"], "projection at "+str(r["i"]))
        previous,stop,_,_=ref.read(source,gray,fields,net,True,shared,counts)
        binding=check.observe(gray,net,False,connected)
        signals=set(previous)
        if connected:
            signals.update(binding["fired"])
            stop=stop or binding["quiet"]
        sustained,contribution=base.read(net,spatial.pool(projected),layer,model,learned,quiet,
                                         weights,sustained,copied,signals,stop)
        trace.trace.quiet=net["quiet"]["connected"]
        evidence.append(dict(i=r["i"],source=previous,fired=binding["fired"],
                             quiet=binding["quiet"],**contribution))
    header=anticipation_study.header(root/run["save"])
    require(all(header[f]==saved[f] for f in ("prediction","source","required","binding"))
            and header["traces"]==trace.snapshot()
            and header["successor"]==dict(saved["successor"],sustained=sustained),"changed learning")
    return old.trace(root,run,start,end,rows,True),evidence


def compare(rows):
    names=["/".join(pair) for pair in lab.desk.TRANSFER for _ in range(2)]
    pairs=base.paired(rows,names)
    for i,pair in enumerate(pairs):
        limit=pair["matched_prefix"] if pair["first_drive"] is None else pair["first_drive"]
        for j in range(limit):
            a,b=(rows[17*(i+offset)+j]["net"] for offset in (0,8))
            require(exact(dict(a,binding=dict(a["binding"],connected=True)),b),
                    "pre-intervention difference")
    return pairs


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
            jobs[save] = pool.submit(validate_batch,root,run,start,end,batch,initial)
            endpoints[save] = end
        for save,job in jobs.items():
            currents[save],changes = job.result()
            evidence.extend(changes)
            print("checked",save,flush=True)
    events.finish()
    require(set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    return dict(endpoints=endpoints,peak_acquisition=peak,currents=currents,source_evidence=evidence)


def audit(root):
    folder=root/"tests"
    study=lab.verify(root)
    meta=k.read(folder/"meta.json")
    iso,bands,_=course.need_study.setup(root.parent/"H237")
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H249","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and iso==study["iso"]
            and meta["setup"]==study["setup"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==lab.sources() and meta["course"]==study["course"]
            and k.read(root.parent/"H248/setup/meta.json")["completed"]<=meta["created"]<=meta["completed"]
            and meta["hashes"]=={key:journal.fingerprint(folder/key) for key in
                ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows=old.history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    specs=list(lab.schedule())
    require(len(rows)==272 and len(meta["runs"])==16 and lab.START==33840 and
            lab.desk.TRANSFER==(("Brinx","Ymint"),("Briny","Ymint"),("Brinx","Xmint"),("Briny","Xmint"))
            and specs==[(arm,i,8*j+i,8,q) for j,arm in enumerate(("frozen","joined"))
                        for i,q in enumerate([38,40,40,38,38,40,40,38])],"fixed test design")
    shared,checks=initial(root,study)
    print("verified lesson",flush=True)
    data=batches(root,meta,study,rows,specs,shared)
    screens=k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera=k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+(7 if g["slot"] else 8)]["captured"])
                                  for g in rows if g["slot"] in (0,9)],task_count=42)
    book=course.lookup_score.reference(root)
    trials=[score.evaluate(folder,rows[j:j+17],book,checks["glyphs"],bands) for j in range(0,272,17)]
    groups={arm:score.group(trials[i*8:i*8+8]) for i,arm in enumerate(lab.TEST)}
    listings=score.crossing(groups,root)
    modules=(course,score,lab,base,old,ref,folder_build,course.lookup_score,course.visual)
    result=dict(protocol="H249",role="tests",windows=len(rows),trials=len(specs),arms=groups,**data,
                comparisons=compare(rows),manifest_sha256=journal.fingerprint(folder/"meta.json"),
                source=journal.fingerprint(Path(__file__)),listings=listings,reference=study["reference"],
                checks={m.__name__:journal.fingerprint(Path(m.__file__)) for m in modules},
                camera=camera,screens=screens,historical_setup=checks,
                primary=sum(t["primary"] for t in trials),both=sum(t["both"] for t in trials),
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
