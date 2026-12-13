"""H255. Free choices across four text positions with the H254 visual readout."""
import argparse
import os
from pathlib import Path
import shutil
import time

import numpy as np

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import indent_study as prior, shift_build as build, terminal_audit as k
from .hundred import budget, process
from .local_study import capture_turn

desk, START = prior.desk, prior.START
TASKS=prior.TASKS+tuple(" "*n+prior.TASKS[q] for n in (2,3) for q in (43,44))
CROSS=((0,0),(3,1),(0,1),(3,0))
CASES=tuple((pair,43+2*((i+j)%4)+second) for i in range(4)
            for j,(pair,second) in enumerate(CROSS))


def spaces(task):
    require(task in range(43,51),"unexpected question")
    return (task-43)//2


def canonical(task):
    return task-2*spaces(task)


def schedule():
    for i,(_,task) in enumerate(CASES):
        yield "joined",i,i,8,task


def sources():
    return {**build.sources(),**{f:journal.fingerprint(Path(__file__).with_name(f))
                              for f in ("shift_study.py","H255.md")}}


def present(device,task):
    require(task in range(43,51),"unexpected instruction")
    text=TASKS[task]
    instruction.validate(text.lstrip(" "))
    device.tap(["alt","tab"])
    time.sleep(.65)
    device.tap(["ctrl","a"])
    time.sleep(.15)
    bench.write(device,text)
    device.tap(["ctrl","s"])
    time.sleep(.65)
    device.tap(["alt","tab"])
    time.sleep(1)


def typing(events,task,start,end):
    for keys in (["alt","tab"],["ctrl","a"],*instruction.keypresses(TASKS[task]),["ctrl","s"],["alt","tab"]):
        events.tap(keys,start,end)


def calibrate(root,guest):
    folder=root/"setup"
    require(not folder.exists(),"preserve calibration")
    entries=[]
    with bench.record(guest,folder,desk.desk.BASE) as (device,camera,take,tmp):
        devices=classroom.check_device(device.stream,guest,training=False)
        screen=tmp/"screen.ppm"
        take(screen)
        initial=journal.save_frame(folder,screen)
        for task in range(47,51):
            start=now()
            device.log(dict(t=start,type="document",origin="extern",values=[task]))
            present(device,task)
            end=take(screen)
            entries.append(dict(task=task,text=TASKS[task],image=journal.save_frame(folder,screen),
                                start=start,end=end))
            time.sleep(.65)
    journal.store(folder/"meta.json",dict(protocol="H255",role="setup",clock=camera.start,initial=initial,
        entries=entries,devices=devices,iso=(guest/"iso.sha256").read_text().split()[0],sources=sources(),
        hashes={f:journal.fingerprint(folder/f) for f in ("actions.jsonl","clock.jsonl","guest.mp4")}))


def position(band):
    # Independent calibration only. No crop is used by the observer.
    rgb=np.frombuffer(band,np.uint8).reshape(55,1280,3)
    dark=rgb.astype(np.uint16).sum(2)<384
    y,x=np.nonzero(dark)
    require(bool(len(x)),"empty calibration line")
    return int(x.min()),dark[:,x.min():x.max()+1]


def setup(root):
    iso,bands,_=prior.setup(root.parent/"H252")
    folder=root/"setup"
    v=k.read(folder/"meta.json")
    require((v["protocol"],v["role"],v["iso"])==("H255","setup",iso) and sorted(v["devices"])==k.DEVICES
            and v["sources"]==sources() and v["hashes"]=={f:journal.fingerprint(folder/f)
            for f in ("actions.jsonl","clock.jsonl","guest.mp4")}, "calibration")
    events=k.Events(folder,v["clock"])
    base=k.pixels(folder,v["initial"])
    require(base[k.BAND]==bands[8],"wrong initial assignment")
    for q,r in zip(range(47,51),v["entries"],strict=True):
        require((r["task"],r["text"])==(q,TASKS[q]),"calibration order")
        events.event("document",[q],r["start"],r["start"])
        typing(events,q,r["start"],r["end"])
        g=k.pixels(folder,r["image"])
        require(g[27*1280*3:k.BAND.start]==base[27*1280*3:k.BAND.start] and
                g[k.BAND.stop:]==base[k.BAND.stop:],"outside task band")
        x,actual=position(g[k.BAND])
        before,plain=position(bands[canonical(q)])
        require(x>before and np.array_equal(plain,actual),"typed line changed beyond indentation")
        bands.append(g[k.BAND])
    events.finish()
    require(len(set(bands))==len(TASKS)==51,"indistinct assignment")
    return iso,bands,k.camera(folder,v["clock"],v["entries"][0]["start"],v["entries"][-1]["end"])


def reference(root):
    parent=root.parent/"H254"
    v=build.verify(parent)
    return dict(study="H255",sources=sources(),reference=journal.fingerprint(parent/"study.json"),
                setup=journal.fingerprint(root/"setup/meta.json"),
                **{f:v[f] for f in ("artifacts","iso","dims","nerva","parent","course","gap","radius")})


def verify(root):
    v=k.read(root/"study.json")
    require(v==reference(root) and all(journal.fingerprint(root/p)==h for p,h in v["artifacts"].items()),
            "H255 inherited state")
    return v


def prepare(root,guest):
    if not (root/"setup/meta.json").exists():
        calibrate(root,guest)
    iso,_,_=setup(root)
    study=reference(root)
    require(iso==study["iso"] and not any((root/p).exists() for p in ("study.json",*study["artifacts"])),
            "H255 preparation")
    for p in study["artifacts"]:
        shutil.copy2(root.parent/"H254"/p,root/p)
    journal.store(root/"study.json",study)


def control(device,trial,first,second,slot):
    def event(tag,item):
        device.log(dict(t=now(),origin="extern",type=tag,values=[trial,slot,item]))
    if slot==0:
        event("restore",first)
        snapshot(device.stream,name=desk.desk.BASE)
        time.sleep(.55)
        for keys,pause in desk.gestures(desk.TRANSFER[CASES[trial][0]]):
            device.tap(keys)
            time.sleep(pause)
        event("handover","preview")
    elif slot==9:
        event("document",second)
        present(device,second)
        event("handover","own")


def run(root,guest):
    if not (root/'study.json').exists():
        prepare(root,guest)
    study = verify(root)
    setup(root)
    iso = study["iso"]
    folder = root/"tests"
    require(iso==study["iso"]==(guest/"iso.sha256").read_text().split()[0] and not folder.exists(),
            "guest or output")
    meta=dict(protocol="H255",role="tests",created=time.time(),runs=[],iso=iso,
              study=journal.fingerprint(root/"study.json"),setup=study["setup"],
              sources=sources(),course=study["course"])
    peak = 0
    with bench.record(guest,folder,desk.desk.old.old.BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,trial,first,second in schedule():
            before = study["parent"]["sha256"]
            source,save = "course.nvm",f"tests/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/source)==before and
                    journal.fingerprint(root/arm)==study["artifacts"][arm],"invalid origin")
            guard = budget(folder,k.N,study["dims"],peak)
            previous = []
            entry=dict(arm=arm,part=part,first=trial*17,previous=[],tick=START,save=save,old=source,
                       before=before,binary=arm,budget=guard,count=17)
            with process(root/arm,k.N,root/source,root/save,expected_tick=START) as (info,query):
                sample = Resources(info["pid"])
                for slot in range(17):
                    control(device,trial,first,second,slot)
                    role = "own" if slot else "preview"
                    obs = capture_turn(device,take,tmp,folder,query,previous,role,-1,slot,START+slot*32)
                    row = dict(i=trial*17+slot,arm=arm,trial=trial,episode=part,task=first if slot<9 else second,
                               stage="first" if slot<9 else "second",demo_task=-1,slot=slot,perturb=[],
                               **obs,system=sample.read())
                    print(journal.compact(row),file=log,flush=True)
                    previous = row["sent"]
            require(info["peak"]<guard["reserve"],"unexpected peak")
            peak = max(peak,info["peak"])
            entry.update(after=journal.fingerprint(root/save),info=info,pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
            print(arm,part,first,second,info["peak"],flush=True)
    names = ("actions.jsonl","clock.jsonl","journal.jsonl","guest.mp4")
    meta.update(completed=time.time(),hashes={p:journal.fingerprint(folder/p) for p in names})
    journal.store(folder/"meta.json",meta)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--guest",type=Path,required=True)
    args=cli.parse_args()
    run(args.archive.resolve(),args.guest.resolve())
