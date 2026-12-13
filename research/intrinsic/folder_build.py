"""H239. Teach the existing visual prediction rule on the full unprojected field."""
import argparse
from collections import Counter
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from . import anticipate, anticipation_study as a, contact_library as lib, folder_desk as desk
from . import need_study, quiet_study, successor_build as build, terminal_audit as k
from .audit import require
from .exposure import filter_frame
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_build import hashes
from .provisional_audit import state
from .sequence_origin import raster

START, END = 30768, 32304
PROGRAMS = ("teach","joined","frozen")
FRAMES = ("question","answer","quiet")


def variant(src,program):
    require(program in PROGRAMS,"observer program")
    teach = program=="teach"
    src = change(src,"    successor: reentry::Successor,", """    successor: reentry::Successor,
    #[serde(default)]
    source: reentry::Prediction,""")
    src = change(src,"        let mut successor = Value::Null;", """        let mut successor = Value::Null;
        let mut source = Value::Null;""")
    if teach:
        site = "        let frame = Frame::read_ppm(&input.frame)?;"
        src = change(src,site,'        if !input.feedback.is_empty() { return Err("teaching copy".into()); }\n'+site)
    site = "                self.h.traces.quiet = inhibition != 0;"
    src = change(src,site,"""                let (raw_fired, raw_pred, raw_quiet, stop, _) = self.h.source.evaluate(
                    local, &patterns, [false; P], LEARN_SOURCE, true, 0,
                    if CONNECT_SOURCE { Some(0) } else { None }, None);
                source = json!({"prediction":raw_pred,"quiet":raw_quiet,"connected":CONNECT_SOURCE});
                if CONNECT_SOURCE {
                    for i in 0..P { fired[i] |= raw_fired[i]; }
                    inhibition |= stop;
                    prediction["relay"] = json!((0..P).filter(|&i| fired[i]).collect::<Vec<_>>());
                    quiet["connected"] = json!(inhibition != 0);
                }
""" + site)
    src = change(src,'"successor":successor,','"successor":successor,"source":source,')
    return src+f"""
const LEARN_SOURCE: bool = {str(teach).lower()};
const CONNECT_SOURCE: bool = {str(program=="joined").lower()};
"""


def source(root):
    before = root.parent/"H231"
    files,baseline,current = lib.sources(before)
    original = root.parent/"setup-H233/results.json"
    ref = k.read(original)
    require(ref["native"]==hashes(files) and ref["library"]==current and ref["nerva"]==lib.LIBRARY
            and ref["lesson"]["endpoint"]==baseline["parent"],"H233 reference")
    src = files["successor.rs"]
    for p,name in zip(build.PROGRAMS,PROGRAMS,strict=True):
        files[p+".rs"]=variant(src,name)
    return files,dict(study="H239",native=hashes(files),library=current,nerva=lib.LIBRARY,
                      reference=journal.fingerprint(original),baseline=baseline["parent"],
                      dims=baseline["dims"],iso=baseline["iso"])


def compile_all(root):
    require(not any((root/p).exists() for p in (*PROGRAMS,"start.nvm","native.json")),"existing binaries")
    files,base = source(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp=Path(work)
        budget(root,k.N,base["dims"],0)
        build.compile_all(tmp,files)
        for p,name in zip(build.PROGRAMS,PROGRAMS,strict=True):
            shutil.copy2(tmp/p,root/name)
    shutil.copyfile(root.parent/"H231/course.nvm",root/"start.nvm")
    base["artifacts"]={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm")}
    journal.store(root/"native.json",base)


def calibration(root):
    folder=root/"setup"
    meta=k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"])==("H239","setup") and
            sorted(meta["devices"])==k.DEVICES and meta["completed"] and
            meta["source"]==journal.fingerprint(Path(desk.__file__)) and
            meta["plan"]==journal.fingerprint(Path(__file__).with_name("H239.md")) and
            meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("actions.jsonl","clock.jsonl","guest.mp4")},"calibration")
    events=k.Events(folder,meta["clock"])
    last=meta["clock"]
    for entry,name in zip(meta["entries"],desk.NAMES,strict=True):
        start,end=entry["start"],entry["end"]
        require(entry["name"]==name and last<=start<end,"source order")
        events.event("source",[name],start,end)
        for keys,_ in desk.prepare_keys(name):
            events.tap(keys,start,end)
        for key in ("l","s","ret"):
            events.tap([key],start,end,"demo")
        events.event("document",[name],start,end)
        q=entry["question_at"]
        require(start<q<end,"teaching frame")
        need_study.typing(events,34,start,q)
        if name in desk.NAMES[:8]:
            require(q<entry["answer_at"]<entry["quiet_at"]<end,"teaching order")
            events.tap([name[0].lower()],q,entry["answer_at"],"demo")
        else:
            require(all(entry[f] is None for f in ("answer","answer_at","quiet","quiet_at")),"withheld")
        last=end
    events.finish()
    camera=k.camera(folder,meta["clock"],meta["entries"][0]["start"],last)
    return meta,camera


class Source:
    """Independent counter reconstruction from sensor rasters. Never supplies input."""
    def __init__(self,saved=None):
        self.layer=anticipate.Anticipation()
        self.quiet=[Counter(),Counter()]
        self.history=[]
        if saved is not None:
            rows=[self.layer.seen,*self.layer.coactive,*self.quiet]
            for row,raw in zip(rows,[saved["seen"],*saved["coactive"],saved["quiet"],saved["shifted"]],strict=True):
                row.update({(0,int(x)):n for x,n in raw.items()})
            self.history=[[(0,x) for x in saved[f]] for f in ("prior","older")]

    def snapshot(self):
        def raw(c):
            return {str(x):n for (_,x),n in c.items()}
        return dict(seen=raw(self.layer.seen),coactive=list(map(raw,self.layer.coactive)),
                    quiet=raw(self.quiet[0]),shifted=raw(self.quiet[1]),
                    prior=[x for _,x in self.history[0]],older=[x for _,x in self.history[1]])

    def predict(self,grid,connected,net=None):
        codes=anticipate.features(grid,"pooled")
        pred=a.predict(self.layer,codes,"exact",[])
        known=[x for x in codes if self.layer.seen[x]>=2]
        excite=[sum(c[x]>=2 for x in known) for c in self.quiet]
        changes=[0]*4
        if net is not None:
            require(not connected,"passive learning")
            if not net["local"]["active"]:
                for lag,prior in enumerate(self.history):
                    for x in prior:
                        c=self.quiet[lag]
                        if c[x]<2:
                            c[x]+=1
                            changes[lag*2]+=1
                            changes[lag*2+1]+=int(c[x]==2)
            optical=net["prediction"]["optical"] if self.history else []
            pred.update(optical=optical,changes=self.layer.learn(self.history[0] if self.history else [],optical))
            self.history=[codes,*self.history[:1]]
        pred.update(afferents=len(self.layer.seen),contacts=sum(map(len,self.layer.coactive)),
                    confirmed=sum(n==2 for c in self.layer.coactive for n in c.values()))
        quiet=quiet_study.respond(len(known),excite,"local" if connected else "teach",changes)
        return dict(prediction=pred,quiet=quiet,connected=connected)

    def read(self,grid,net,connected):
        value=self.predict(grid,connected)
        pred=value["prediction"]
        pred.update(optical=net["prediction"]["optical"],changes=[0]*4)
        require(value==net["source"],"frozen raw-field projection")
        return pred["fired"] if connected else [],value["quiet"]["connected"]


def teach(root,study,meta):
    training=root/"train"
    (training/"frames").mkdir(parents=True)
    start,dest=root/"start.nvm",root/"course.nvm"
    require(not dest.exists() and journal.fingerprint(start)==study["baseline"]["sha256"],"origin")
    peak=0
    rows=[]
    with TemporaryDirectory(dir=root) as work:
        tmp=Path(work)
        frame=tmp/"sensor.ppm"
        for entry in meta["entries"][:8]*2:
            for field in FRAMES:
                raw=tmp/"raw.ppm"
                journal.restore_frame(root/"setup",entry[field],raw)
                image=journal.save_frame(training,raw)
                require(image==entry[field],"demo image")
                filter_frame(raw,frame)
                rows.append(dict(i=len(rows),image=image,sensor=journal.save_frame(training,frame),
                                 t=entry[field+"_at"]))
        def replay(old,new,begin,end):
            nonlocal peak
            guard=budget(root,k.N,study["dims"],peak)
            with process(root/"teach",k.N,old,new,expected_tick=START+32*begin) as (info,query):
                out=[]
                for r in rows[begin:end]:
                    journal.restore_frame(training,r["sensor"],frame)
                    out.append(query(frame,[]))
            require(info["peak"]<guard["reserve"],"course memory")
            peak=max(peak,info["peak"])
            return out
        direct=replay(start,dest,0,48)
        middle,joined=tmp/"half",tmp/"joined"
        resumed=replay(start,middle,0,24)+replay(middle,joined,24,48)
        require(all(exact(x,y) for x,y in zip(direct,resumed,strict=True))
                and journal.fingerprint(dest)==journal.fingerprint(joined),"course restart")
    counters=Source()
    with (root/"course.jsonl").open("x") as f:
        for r,v in zip(rows,direct,strict=True):
            require(counters.predict(raster(training,r),False,v)==v["source"],f"teaching event {r['i']}")
            print(journal.compact(dict(r,net=v)),file=f)
    header=a.header(dest)
    origin=a.header(start)
    require(header["source"]==counters.snapshot() and header["prediction"]==origin["prediction"]
            and header["successor"]["weights"]==origin["successor"]["weights"],"stored contacts")
    endpoint=state(root,"course.nvm",journal.fingerprint(dest),END,[])
    result=dict(protocol="H239",peak=peak,reference=study["reference"],samples=len(rows),
                trace=journal.fingerprint(root/"course.jsonl"),endpoint=endpoint,start=study["baseline"],
                confirmed=direct[-1]["source"]["prediction"]["confirmed"],
                changes=sum(r["source"]["prediction"]["changes"][2] for r in direct))
    journal.store(root/"course.json",result)
    print("verified lesson",result,flush=True)
    return endpoint


def sources():
    return {f:journal.fingerprint(Path(__file__).with_name(f))
            for f in ("H239.md","folder_desk.py","folder_build.py","contact_library.py","exposure.py")}


def verify(root):
    study=k.read(root/"study.json")
    saved=k.read(root/"course.json")
    _,expected=source(root)
    require(all(study[key]==value for key,value in expected.items()) and
            study["artifacts"]=={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm","course.nvm")}
            and all(sizes(root/p)==study["dims"] for p in PROGRAMS) and study["sources"]==sources()
            and study["setup"]==journal.fingerprint(root/"setup/meta.json")
            and study["course"]==journal.fingerprint(root/"course.json")
            and saved["trace"]==journal.fingerprint(root/"course.jsonl")
            and saved["endpoint"]==study["parent"] and study["artifacts"]["course.nvm"]==saved["endpoint"]["sha256"]
            and study["artifacts"]["start.nvm"]==saved["start"]["sha256"],"H239 provenance")
    return study


def run(root):
    memory_limit(100_000_000)
    if not (root/"native.json").exists():
        compile_all(root)
    meta,camera=calibration(root)
    study=k.read(root/"native.json")
    _,expected=source(root)
    require(all(study[key]==value for key,value in expected.items()) and meta["iso"]==study["iso"]
            and study["artifacts"]=={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm")},"native")
    study.update(sources=sources(),camera=camera,setup=journal.fingerprint(root/"setup/meta.json"))
    study["parent"]=teach(root,study,meta)
    study["course"]=journal.fingerprint(root/"course.json")
    study["artifacts"]["course.nvm"]=journal.fingerprint(root/"course.nvm")
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",journal.fingerprint(root/"study.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    run(cli.parse_args().archive.resolve())
