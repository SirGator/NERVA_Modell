"""H248. Verify the GUI demonstration, then replay only attenuated frames and no external keys."""
import argparse
from collections import Counter
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from .audit import require
from . import anticipation_study, folder_lines as visual, lookup_score, need_study
from . import role_build as build, role_desk as desk, terminal_audit as k
from .exposure import filter_frame
from .follow_lines import STEP, digest
from .hundred import budget, process
from .hundred_audit import exact
from .hundred_controls import memory_limit
from .provisional_audit import state
from .sequence_origin import raster

FRAMES = ("question","answer","quiet")
P = len(k.PORTS)


def listing(screen, book):
    """Match the eight unchanged entries in column order and return the new edge words."""
    upper, lower = (visual.words(screen[i*STEP:(i+1)*STEP]) for i in (1,2))
    require(len(upper)==len(lower)==5 and len(upper[0])==len(lower[-1])==5, "listing shape")
    middle = [v for pair in zip(upper,lower,strict=True) for v in pair][1:-1]
    require(all(np.array_equal(x,y) for x,y in zip(middle,book["home"],strict=True)) and
            np.array_equal(screen[:STEP],book["echo"]) and
            np.array_equal(screen[3*STEP:4*STEP],book["prompt"]) and not screen[4*STEP:].any(),
            "old entries or prompt changed")
    return upper[0], lower[-1]


def verify_gestures(events, pair, when, end):
    for keys,wait in desk.gestures(pair):
        events.tap(keys,when,end)
        when=events.last+round(wait*1_000_000)
    return when


def setup(root):
    folder=root/"setup"
    meta=k.read(folder/"meta.json")
    iso,bands,_=need_study.setup(root.parent/"H237")
    require((meta["protocol"],meta["role"],meta["iso"])==("H248","setup",iso) and
            meta["completed"] and sorted(meta["devices"])==k.DEVICES and meta["sources"]==desk.sources()
            and meta["hashes"]=={f:journal.fingerprint(folder/f) for f in
                ("clock.jsonl","actions.jsonl","guest.mp4")} and len(meta["entries"])==8, "demonstration")
    events=k.Events(folder,meta["clock"])
    book=lookup_score.reference(root)
    glyphs=[{},{}]
    parts=[set(),set()]
    stored=set()
    times=[]
    base=visual.image(folder,meta["base"])[1]
    require(np.array_equal(base[:STEP],book["prompt"]) and not base[STEP:].any(),"initial prompt")
    for j,pair in enumerate(desk.LESSON):
        items=meta["entries"][2*j:2*j+2]
        head=items[0]
        events.event("source",[j,8],head["start"],head["start"])
        when=verify_gestures(events,pair,head["start"],head["document"])
        for key in ("l","s","ret"):
            events.tap([key],when,head["document"],"demo")
            when=events.last+250000
        # Thunar changes the window list in the top panel. Require the exact
        # same panel and desktop after each setup, plus the old terminal below.
        require(head["initial"]==meta["entries"][0]["initial"] and len(head["created"])==3
                and k.pixels(folder,head["initial"])[27*1280*3:]==k.pixels(folder,meta["base"])[27*1280*3:],
                "lab changed terminal")
        for key in head["created"]:
            k.pixels(folder,key)
        task,screen=visual.image(folder,head["listed"])
        require(task.tobytes()==bands[8], "initial assignment")
        left,right=listing(screen,book)
        for i,(tag,cell,constant) in enumerate(((pair[0][-1],left[-1],left[:-1]),
                                                (pair[1][0].lower(),right[0],right[1:]))):
            require(glyphs[i].setdefault(tag,digest(cell))==digest(cell),"variable letter changed")
            parts[i].add(digest(constant))
        for n,(entry,q) in enumerate(zip(items,desk.questions(j),strict=True)):
            t=entry["document"]
            require((entry["pair"],entry["task"],entry["example"])==(list(pair),q,2*j+n)
                    and all(entry[key]==head[key] for key in ("initial","created","listed","start"))
                    and when<=t<entry["question_at"]<entry["answer_at"]<entry["quiet_at"]<entry["end"],
                    "example order")
            events.event("document",[j,q],t,t)
            need_study.typing(events,q,t,entry["question_at"])
            events.tap([desk.answer(pair,q)],entry["question_at"],entry["answer_at"],"demo")
            text,before=visual.image(folder,entry["question"])
            prompt,after=visual.image(folder,entry["answer"])
            require(text.tobytes()==prompt.tobytes()==bands[q] and np.array_equal(before,screen)
                    and entry["answer"]==entry["quiet"] and np.array_equal(after[:3*STEP],screen[:3*STEP])
                    and not after[4*STEP:].any() and
                    book["letters"].get(digest(after[3*STEP:4*STEP]))==desk.answer(pair,q),
                    "wrong assignment or optical outcome")
            times.extend(entry[f+"_at"] for f in FRAMES)
            stored.add(entry["question"])
            if n==0:
                events.tap(["backspace"],entry["end"],items[1]["document"],"demo")
                when=events.last+550000
    events.finish()
    require(len(stored)==8 and all(set(x)=={"x","y"} and len(set(x.values()))==2 for x in glyphs)
            and all(len(x)==1 for x in parts), "incomplete crossing")
    camera=k.camera(folder,meta["clock"],times[0],times[-1],times)
    return meta,dict(camera=camera,glyphs=glyphs,alphabet=book["proof"])


class Check:
    """Independent model using full Boolean exemplars rather than delta lists."""
    def __init__(self):
        self.images=[]
        self.rows=[]
        self.prior=None

    def observe(self, gray, net, learn, connected):
        now=(gray<=71).ravel()
        mask=self.mask()
        hits=[i for i,x in enumerate(self.images) if mask.any() and np.array_equal(now[mask],x[mask])]
        active={j for i in hits for j,n in self.rows[i].items() if n==2}
        changes=0
        if learn:
            outputs=set(net["prediction"]["optical"])
            if not net["local"]["active"]:
                outputs.add(P)
            if outputs and self.prior is not None:
                index=next((i for i,v in enumerate(self.images) if np.array_equal(self.prior,v)),None)
                if index is None:
                    index=len(self.images)
                    self.images.append(self.prior)
                    self.rows.append(Counter())
                for j in outputs:
                    if self.rows[index][j]<2:
                        self.rows[index][j]+=1
                        changes+=1
            self.prior=now
        measured=dict(learn=learn,connected=connected,units=len(self.images),hits=len(hits),
                      varying=int(self.mask().sum()),contacts=sum(map(len,self.rows)),changes=changes,
                      confirmed=sum(v==2 for row in self.rows for v in row.values()),
                      fired=sorted(active-{P}),quiet=P in active)
        require(net["binding"]==measured, "independent variable-site response")
        return measured

    def mask(self):
        if not self.images:
            return np.zeros(0,bool)
        return np.logical_or.reduce(self.images)!=np.logical_and.reduce(self.images)

    def verify(self, path):
        b=anticipation_study.header(path)["binding"]
        def unpack(words):
            return np.unpackbits(np.asarray(words,dtype="<u8").view(np.uint8),bitorder="little")
        require(np.array_equal(unpack(b["base"]),self.images[0]) and
                np.array_equal(unpack(b["prior"]),self.prior) and
                np.array_equal(unpack(b["varying"]),self.mask()), "stored mask")
        for raw,gray,row in zip(b["units"],self.images,self.rows,strict=True):
            require(raw["different"]==np.flatnonzero(gray!=self.images[0]).tolist() and
                    raw["weights"]==[row[j] for j in range(P+1)], "stored contacts")


def sources():
    return dict(desk.sources(),**{f:journal.fingerprint(Path(__file__).with_name(f))
                                  for f in ("role_build.py","role_course.py")})


def teach(root):
    meta,checks=setup(root)
    study=k.read(root/"native.json")
    _,base=build.source(root)
    require(all(study[key]==value for key,value in base.items()) and study["iso"]==meta["iso"] and
            all(journal.fingerprint(root/f)==study["artifacts"][f] for f in (*build.PROGRAMS,"start.nvm"))
            and study["baseline"]["sha256"]==study["artifacts"]["start.nvm"], "programs or initial state")
    training=root/"train"
    start,dest=root/"start.nvm",root/"course.nvm"
    require(not dest.exists() and not training.exists(), "preserve session")
    (training/"frames").mkdir(parents=True)
    peak=0
    rows=[]
    with TemporaryDirectory(dir=root) as work:
        tmp=Path(work)
        frame,raw=tmp/"sensor.ppm",tmp/"raw.ppm"
        for e in meta["entries"]*2:
            for field in FRAMES:
                journal.restore_frame(root/"setup",e[field],raw)
                image=journal.save_frame(training,raw)
                require(image==e[field],"visible sample")
                filter_frame(raw,frame)
                rows.append(dict(i=len(rows),image=image,sensor=journal.save_frame(training,frame),t=e[field+"_at"]))
        def replay(binary,source,target,begin,end):
            nonlocal peak
            guard=budget(root,k.N,study["dims"],peak)
            with process(binary,k.N,source,target,expected_tick=build.START+32*begin) as (info,query):
                out=[]
                for r in rows[begin:end]:
                    journal.restore_frame(training,r["sensor"],frame)
                    out.append(query(frame,[]))
            require(info["peak"]<guard["reserve"], "lesson memory")
            peak=max(peak,info["peak"])
            return out
        direct=replay(root/"teach",start,dest,0,48)
        print("direct complete",flush=True)
        middle,joined=tmp/"half",tmp/"resumed"
        resumed=replay(root/"teach",start,middle,0,24)+replay(root/"teach",middle,joined,24,48)
        require(all(exact(x,y) for x,y in zip(direct,resumed,strict=True)) and
                journal.fingerprint(dest)==journal.fingerprint(joined),"course restart")
        print("restart complete",flush=True)
        control=tmp/"parent"
        original=replay(root.parent/"H242/joined",start,control,0,48)
        require(all(exact(x,{k:v for k,v in y.items() if k!="binding"})
                    for x,y in zip(original,direct,strict=True)), "preexisting paths changed")
        header=anticipation_study.header(dest)
        header.pop("binding")
        require(header==anticipation_study.header(control),"old checkpoint fields")
        with dest.open("rb") as a,control.open("rb") as b:
            for f in (a,b):
                f.seek(8)
                f.seek(12+int.from_bytes(f.read(4),"little"))
            require(a.read(44*k.N)==b.read(44*k.N) and len(a.read())==len(b.read())==8, "kernel payload")
        print("parent exact",flush=True)
    check=Check()
    with (root/"course.jsonl").open("x") as f:
        for r,v in zip(rows,direct,strict=True):
            check.observe(raster(training,r),v,True,False)
            print(journal.compact(dict(r,net=v)),file=f)
    check.verify(dest)
    endpoint=state(root,"course.nvm",journal.fingerprint(dest),build.END,[])
    result=dict(protocol="H248",peak=peak,setup=checks,trace=journal.fingerprint(root/"course.jsonl"),
                endpoint=endpoint,start=study["baseline"],samples=len(rows),restart=True,parent_exact=True,
                learned=direct[-1]["binding"])
    journal.store(root/"course.json",result)
    study["artifacts"]["course.nvm"]=endpoint["sha256"]
    study.update(setup=journal.fingerprint(root/"setup/meta.json"),parent=endpoint,
                 course=journal.fingerprint(root/"course.json"),sources=sources())
    journal.store(root/"study.json",study)
    print("verified lesson",result["learned"],endpoint["sha256"])


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    teach(cli.parse_args().archive.resolve())
