"""H243. Test one visible assignment, without a prior command request or a teacher."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import required_study as old, terminal_audit as k
from .hundred import budget, process
from .local_study import capture_turn

NAMES = ("Afern","Bfern","Cfern","Dfern")
CONDITIONS = ("visible","missing","reworded","last")
TASKS = old.TASKS + ("Write the initial of the first folder name.",)
START = old.START
desk = old.desk


def schedule():
    for index,task in enumerate((34,34,42,40)):
        for part in range(4):
            trial=index*4+part
            yield "joined",trial,trial,task,task


def sources():
    files=("H243.md","lookup_study.py","folder_desk.py","local_study.py","required_study.py")
    return {f:journal.fingerprint(Path(__file__).with_name(f)) for f in files}


def prepare_keys(name):
    """External laboratory only. Retain the timing of the earlier Thunar setup."""
    require(name in NAMES,"new name")
    yield ["alt","f2"],.65
    yield ["ctrl","a"],0.
    for index,key in enumerate("thunar"):
        yield [key],.69 if index==5 else .04
    yield ["ret"],1.65
    yield ["ctrl","shift","n"],.65
    for keys in instruction.keypresses(name):
        yield keys,.045
    yield ["ret"],1.
    yield ["alt","f4"],1.2


def calibrate(root,guest):
    folder=root/"setup"
    require(not folder.exists() and shutil.disk_usage(root).free>10*2**30,"preserve lab or disk")
    iso=(guest/"iso.sha256").read_text().split()[0]
    with bench.record(guest,folder,desk.BASE) as (device,camera,take,tmp):
        devices=classroom.check_device(device.stream,guest,training=False)
        screen=tmp/"screen.ppm"
        take(screen)
        initial=journal.save_frame(folder,screen)
        start=now()
        device.log(dict(t=start,type="document",origin="extern",values=[42]))
        desk.old.present(device,TASKS[42])
        end=take(screen)
        image=journal.save_frame(folder,screen)
        time.sleep(.65)
    meta=dict(protocol="H243",role="setup",clock=camera.start,devices=devices,initial=initial,
              start=start,end=end,image=image,task=42,text=TASKS[42],iso=iso,sources=sources(),
              hashes={f:journal.fingerprint(folder/f) for f in ("actions.jsonl","clock.jsonl","guest.mp4")})
    journal.store(folder/"meta.json",meta)


def typing(events,task,start,end):
    for keys in (["alt","tab"],["ctrl","a"],*instruction.keypresses(TASKS[task]),["ctrl","s"],["alt","tab"]):
        events.tap(keys,start,end)


def setup(root):
    iso,bands,_,_=old.setup(root.parent/"H242")
    folder=root/"setup"
    v=k.read(folder/"meta.json")
    require((v["protocol"],v["role"],v["task"],v["text"],v["iso"])==("H243","setup",42,TASKS[42],iso)
            and sorted(v["devices"])==k.DEVICES and v["sources"]==sources()
            and v["hashes"]=={f:journal.fingerprint(folder/f) for f in
                               ("actions.jsonl","clock.jsonl","guest.mp4")},"calibration")
    events=k.Events(folder,v["clock"])
    events.event("document",[42],v["start"],v["start"])
    typing(events,42,v["start"],v["end"])
    events.finish()
    a,b=(k.pixels(folder,v[f]) for f in ("initial","image"))
    require(a[k.BAND]==bands[8] and a[27*1280*3:k.BAND.start]==b[27*1280*3:k.BAND.start]
            and a[k.BAND.stop:]==b[k.BAND.stop:],"unexpected change beyond the assignment")
    bands.append(b[k.BAND])
    require(len(set(bands))==len(TASKS)==43,"indistinct assignments")
    return iso,bands,k.camera(folder,v["clock"],v["start"],v["end"])


def reference(root):
    origin=root.parent/"H242"
    before=old.verify(origin)
    return dict(study="H243",reference=journal.fingerprint(origin/"study.json"),
                setup=journal.fingerprint(root/"setup/meta.json"),sources=sources(),
                artifacts={p:before["artifacts"][p] for p in ("joined","course.nvm")},
                **{f:before[f] for f in ("parent","iso","course","dims","nerva")})


def verify(root):
    v=k.read(root/"study.json")
    require(v==reference(root) and all(journal.fingerprint(root/p)==h for p,h in v["artifacts"].items()),
            "H243 setup or inherited state")
    return v


def prepare(root,guest):
    require(not any((root/p).exists() for p in ("study.json","joined","course.nvm")),"preserve files")
    if not (root/"setup/meta.json").exists():
        calibrate(root,guest)
    iso,_,_=setup(root)
    study=reference(root)
    require(iso==study["iso"],"ISO")
    for p in study["artifacts"]:
        shutil.copy2(root.parent/"H242"/p,root/p)
    journal.store(root/"study.json",study)


def control(device,trial,task,take,tmp,folder):
    def event(tag,item):
        device.log(dict(t=now(),origin="extern",type=tag,values=[trial,0,item]))
    event("restore",task)
    snapshot(device.stream,name=desk.BASE)
    time.sleep(.55)
    opened=False
    created=None
    for keys,pause in prepare_keys(NAMES[trial%4]):
        device.tap(keys)
        time.sleep(pause)
        if keys==["ctrl","shift","n"]:
            opened=True
        elif keys==["ret"] and opened:
            take(tmp/"folder.ppm")
            created=journal.save_frame(folder,tmp/"folder.ppm")
    require(created is not None,"missing folder capture")
    if CONDITIONS[trial//4]!="missing":
        for key in ("l","s","ret"):
            device.tap([key],"demo")
            time.sleep(.7 if key=="ret" else .25)
    event("document",task)
    desk.old.present(device,TASKS[task])
    event("handover","preview")
    return created


def run(root,guest):
    if not (root/"study.json").exists():
        prepare(root,guest)
    study=verify(root)
    iso,_,_=setup(root)
    folder=root/"tests"
    require(iso==study["iso"]==(guest/"iso.sha256").read_text().split()[0] and not folder.exists(),
            "guest or output")
    meta=dict(protocol="H243",role="tests",created=time.time(),runs=[],iso=iso,
              study=journal.fingerprint(root/"study.json"),setup=study["setup"],
              sources=sources(),course=study["course"])
    peak=0
    with bench.record(guest,folder,desk.old.old.BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,trial,task,_ in schedule():
            before=study["parent"]["sha256"]
            source,save="course.nvm",f"tests/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/source)==before and
                    journal.fingerprint(root/arm)==study["artifacts"][arm],"invalid origin")
            guard=budget(folder,k.N,study["dims"],peak)
            previous=[]
            entry=dict(arm=arm,part=part,first=trial*9,previous=[],tick=START,save=save,old=source,
                       before=before,binary=arm,budget=guard,count=9)
            with process(root/arm,k.N,root/source,root/save,expected_tick=START) as (info,query):
                sample=Resources(info["pid"])
                entry["created"]=control(device,trial,task,take,tmp,folder)
                for slot in range(9):
                    role="own" if slot else "preview"
                    obs=capture_turn(device,take,tmp,folder,query,previous,role,-1,slot,START+slot*32)
                    row=dict(i=trial*9+slot,arm=arm,trial=trial,episode=part,task=task,stage="first",
                             demo_task=-1,slot=slot,perturb=[],**obs,system=sample.read())
                    print(journal.compact(row),file=log,flush=True)
                    previous=row["sent"]
            require(info["peak"]<guard["reserve"],"unexpected peak")
            peak=max(peak,info["peak"])
            entry.update(after=journal.fingerprint(root/save),info=info,pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
            print(CONDITIONS[trial//4],NAMES[trial%4],task,info["peak"],flush=True)
    names=("actions.jsonl","clock.jsonl","journal.jsonl","guest.mp4")
    meta.update(completed=time.time(),hashes={p:journal.fingerprint(folder/p) for p in names})
    journal.store(folder/"meta.json",meta)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--guest",type=Path,required=True)
    args=cli.parse_args()
    run(args.archive.resolve(),args.guest.resolve())
