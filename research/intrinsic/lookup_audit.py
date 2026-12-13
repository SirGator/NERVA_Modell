"""H243. Independently certify the single visible request, all input histories and terminal evidence."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from multiprocessing import get_context
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import lookup_score as score, lookup_study as lab, required_audit as ref
from . import follow_audit as old, terminal_audit as k
from .hundred_audit import exact
from .hundred_controls import memory_limit


class SetupEvents(k.Events):
    """Consume only laboratory gestures between restoration and the first sensor sample."""
    def event(self,tag,values,start,end,origin="extern"):
        super().event(tag,values,start,end,origin)
        if tag!="restore":
            return
        trial,slot,task=values
        require(slot==0 and 0<=trial<16,"setup order")
        when=self.last+550_000
        for keys,pause in lab.prepare_keys(lab.NAMES[trial%4]):
            self.tap(keys,when,end)
            when=self.last+round(pause*1_000_000)
        if trial//4!=1:
            for key,wait in (("l",250_000),("s",250_000),("ret",700_000)):
                self.tap([key],when,end,"demo")
                when=self.last+wait
        self.event("document",values,when,end)
        lab.typing(self,task,self.last,end)


def image_checks(folder,rows,bands,runs):
    """Account for setup-only photographs separately from every sensory input."""
    images=set()
    created={run["created"] for run in runs}
    for key in created:
        k.pixels(folder,key)
    changes=0
    inputs={}
    for r in rows:
        key=r["image"]
        if key not in inputs:
            raw=k.pixels(folder,key)
            require(k.pixels(folder,r["sensor"])==raw.translate(k.ATTENUATE),"attenuation")
            inputs[key]=(r["sensor"],bands.index(raw[k.BAND]))
        require(inputs[key]==(r["sensor"],r["task"]),"sensor or task changed")
        if r["after"] not in images:
            k.pixels(folder,r["after"])
        images.update((key,r["sensor"],r["after"]))
        changes+=int(key!=r["after"])
    require(created.isdisjoint(images) and {v+".png" for v in created|images}==
            {p.name for p in (folder/"frames").iterdir()},"setup image leaked or extra frames")
    return dict(files=len(created|images),inputs=len(inputs),setup=len(created),
                matching_task_band=len(rows),changed_after=changes)


def contrasts(folder,batches):
    """Find changes in each pair through the first different action, including delayed effects."""
    def screen(row):
        return np.frombuffer(k.pixels(folder,row["sensor"]),np.uint8).reshape(800,1280,3)
    views=[screen(b[0]) for b in batches]
    pairs=[]
    for i,j in combinations(range(len(batches)),2):
        if i%4!=j%4 and i//4!=j//4:
            continue
        diff=np.any(views[i]!=views[j],axis=2)
        first=dict(sensor=None,drive=None,choice=None)
        for a,b in zip(batches[i],batches[j],strict=True):
            require(a["executed"]==b["executed"],"different copies before divergent action")
            if a["sensor"]!=b["sensor"] and first["sensor"] is None:
                first["sensor"]=a["slot"]
            if first["sensor"] is None:
                require(exact(a["net"],b["net"]),"different neural response on identical history")
            if first["drive"] is None and any(x[key]!=y[key] for x,y in
                    zip(a["net"]["bins"],b["net"]["bins"],strict=True) for key in ("relay","inhibition")):
                first["drive"]=a["slot"]
            if a["sent"]!=b["sent"]:
                first["choice"]=a["slot"]
                break
        pairs.append(dict(left=i,right=j,first=first,changed=int(diff.sum()),task=int(diff[80:135].sum()),
                          panel=int(diff[:27].sum()),name=int(diff[283:302,231:281].sum()),
                          terminal=int(diff[264:454,230:1032].sum())))
    return pairs


def audit(root):
    folder=root/"tests"
    study=lab.verify(root)
    meta=k.read(folder/"meta.json")
    iso,bands,setup=lab.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H243","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and iso==study["iso"]
            and meta["setup"]==study["setup"]==journal.fingerprint(root/"setup/meta.json")
            and meta["study"]==journal.fingerprint(root/"study.json") and meta["sources"]==lab.sources()
            and meta["course"]==study["course"]==journal.fingerprint(root.parent/"H242/course.json")
            and meta["created"]<=meta["completed"] and meta["hashes"]=={key:journal.fingerprint(folder/key)
                for key in ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows=old.history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==144 and len(meta["runs"])==16 and lab.START==32304
            and lab.NAMES==("Afern","Bfern","Cfern","Dfern")
            and lab.CONDITIONS==("visible","missing","reworded","last")
            and list(lab.schedule())==[("joined",t,t,q,q) for t,q in enumerate([34]*8+[42]*4+[40]*4)],
            "fixed test design")
    batches=[rows[i:i+9] for i in range(0,len(rows),9)]
    start=study["parent"]
    initial=ref.base.initial(root,study)
    initial[5]["required"]=ref.anticipation_study.header(root/"course.nvm")["required"]
    ref.lesson(root.parent/"H242",initial[5]["required"])
    last,peak=meta["clock"],0
    events=SetupEvents(folder,last)
    jobs,endpoints,currents={},{},{}
    evidence=[]
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("spawn")) as pool:
        for spec,run,batch in zip(lab.schedule(),meta["runs"],batches,strict=True):
            arm,part,j,_,_=spec
            save=f"tests/states/{arm}-{part}.nvm"
            require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                     run["before"],run["save"],run["tick"],run["previous"])==
                    (j*9,arm,part,arm,9,"course.nvm",start["sha256"],save,lab.START,[]),"state identity")
            end=old.state(root,save,run["after"],lab.START+32*9,run["pending"])
            last,peak=old.verify_run(folder,run,start,end,batch,events,last,peak,spec,typing=lab.typing)
            jobs[save]=pool.submit(ref.validate_batch,root,run,start,end,batch,initial)
            endpoints[save]=end
        for save,job in jobs.items():
            currents[save],changes=job.result()
            evidence.extend(changes)
            print("checked",save,flush=True)
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"extra state")
    screens=image_checks(folder,rows,bands,meta["runs"])
    camera=k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    old.video(folder,camera,bands,[(b[0]["task"],b[0]["t"],b[-1]["captured"]) for b in batches],task_count=43)
    book=score.reference(root)
    sources=score.listings(folder,batches,book)
    outcomes=[score.evaluate(folder,b,book,sources,bands) for b in batches]
    pairs=contrasts(folder,batches)
    rehearsal=k.replay(root,"tests",study,meta,rows)
    data=dict(protocol="H243",role="tests",windows=len(rows),trials=len(batches),outcomes=outcomes,
              manifest_sha256=journal.fingerprint(folder/"meta.json"),source=journal.fingerprint(Path(__file__)),
              checks={m.__name__:journal.fingerprint(Path(m.__file__)) for m in (lab,old,ref,ref.base,score)},
              reference=study["reference"],alphabet=book["proof"],peak=rehearsal,peak_acquisition=peak,
              endpoints=endpoints,camera=camera,screens=screens,setup=setup,currents=currents,
              source_evidence=evidence,comparisons=pairs,replayed=True,
              primary=sum(r["primary"] for r in outcomes))
    require(not (folder/"audit.json").exists(),"preserve prior audit")
    journal.store(folder/"audit.json",data)
    print("verified",len(rows),data["primary"],"/",data["trials"],journal.fingerprint(folder/"audit.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    audit(cli.parse_args().archive.resolve())
