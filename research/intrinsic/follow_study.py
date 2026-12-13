"""H223. Run two tasks through one uninterrupted H220 observer.

The laboratory switches the document via ordinary key events while no
pixels are sampled by the network. The full camera and lab log stay on.
"""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import follow_desk as desk, quiet_study as old, terminal_audit as k
from . import anticipation_setup as prep
from .hundred import budget, process
from .local_study import capture_turn

TEST = ("keep","reset")
TASKS = desk.TASKS
START = old.END
FILES = ("H223.md","follow_desk.py","follow_study.py",*old.FILES)


def sources():
    return {f:journal.fingerprint(Path(__file__).with_name(f)) for f in FILES}


def schedule():
    for index,arm in enumerate(TEST):
        for part,(first,second) in enumerate(zip(desk.FIRST,desk.SECOND,strict=True)):
            yield arm,part,8*index+part,first,second


def typing(events,task,start,end):
    for keys in (["alt","tab"],["ctrl","a"],*instruction.keypresses(TASKS[task]),["ctrl","s"],["alt","tab"]):
        events.tap(keys,start,end)


def setup(root):
    iso,bands,_,_ = prep.setup(root.parent/"H217")
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],meta["iso"])==("H223","setup",iso) and
            sorted(meta["devices"])==k.DEVICES and meta["completed"] and
            meta["source"]==journal.fingerprint(Path(desk.__file__)) and
            meta["plan"]==journal.fingerprint(Path(__file__).with_name("H223.md")) and
            meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("actions.jsonl","clock.jsonl","guest.mp4")},"calibration")
    base = k.pixels(folder,meta["initial"])
    require(base[k.BAND]==bands[8],"initial document")
    events = k.Events(folder,meta["clock"])
    last = meta["clock"]
    panel = {}
    for entry,task in zip(meta["entries"],desk.SECOND,strict=True):
        start,end = entry["start"],entry["end"]
        require((entry["task"],entry["text"])==(task,TASKS[task]) and last<=start<end,"document order")
        events.event("document",[task],start,start)
        typing(events,task,start,end)
        rgb = k.pixels(folder,entry["image"])
        # Only the assignment band is calibrated here. Record any redraw in
        # the Xfce panel and check all actual inputs separately in the audit.
        top = 27*1280*3
        panel[task] = sum(a!=b for a,b in zip(rgb[:top],base[:top],strict=True))
        require(rgb[top:k.BAND.start]==base[top:k.BAND.start] and rgb[k.BAND.stop:]==base[k.BAND.stop:],
                "unexpected change outside assignment")
        bands.append(rgb[k.BAND])
        last = end
    events.finish()
    require(len(set(bands))==len(TASKS)==26,"distinct tasks")
    camera = k.camera(folder,meta["clock"],meta["entries"][0]["start"],last)
    camera["panel_changed_channels"] = panel
    return iso,bands,camera


def reference(root):
    previous = root.parent/"H220"
    model = old.build.verify(previous)
    course = old.course(previous)
    report = k.read(previous/"tests/audit.json")
    require(report["replayed"] and report["arms"]["local"]["primary"]==8 and
            report["manifest_sha256"]==journal.fingerprint(previous/"tests/meta.json") and
            model["iso"]==k.read(root/"setup/meta.json")["iso"],"origin")
    return dict(study="H223",iso=model["iso"],dims=model["dims"],training=model["training"],
                reference=journal.fingerprint(previous/"study.json"),
                course=journal.fingerprint(previous/"course.json"),
                audit=journal.fingerprint(previous/"tests/audit.json"),
                setup=journal.fingerprint(root/"setup/meta.json"),sources=sources(),
                parent=course["endpoint"],artifacts={"local":model["artifacts"]["local"],
                                                   "course.nvm":course["endpoint"]["sha256"]})


def verify(root):
    study = k.read(root/"study.json")
    require(study==reference(root) and all(journal.fingerprint(root/f)==h
            for f,h in study["artifacts"].items()),"H223 provenance")
    return study


def prepare(root):
    setup(root)
    study = reference(root)
    require(not any((root/p).exists() for p in ("study.json",*study["artifacts"])),"preserve lab")
    for p in study["artifacts"]:
        shutil.copy2(root.parent/"H220"/p,root/p)
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",journal.fingerprint(root/"study.json"),flush=True)


def control(device,trial,arm,first,second,slot):
    def event(tag,item):
        device.log(dict(t=now(),origin="extern",type=tag,values=[trial,slot,item]))
    if slot==0:
        event("restore",first)
        snapshot(device.stream,name=desk.old.name(first))
        time.sleep(.55)
        event("handover","preview")
    elif slot==9:
        event("document",second)
        if arm=="reset":
            event("desktop",first)
            snapshot(device.stream,name=desk.old.name(first))
            time.sleep(.55)
        desk.present(device,TASKS[second])
        event("handover","own")


def run(root,guest):
    study = verify(root)
    iso,_,_ = setup(root)
    folder = root/"tests"
    require(iso==study["iso"]==(guest/"iso.sha256").read_text().split()[0] and not folder.exists(),
            "guest or output")
    meta=dict(protocol="H223",role="tests",created=time.time(),runs=[],iso=iso,
              study=journal.fingerprint(root/"study.json"),setup=study["setup"],
              sources=sources(),course=study["course"])
    peak = 0
    with bench.record(guest,folder,desk.old.BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,trial,first,second in schedule():
            before = study["parent"]["sha256"]
            source,save = "course.nvm",f"tests/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/source)==before and
                    journal.fingerprint(root/"local")==study["artifacts"]["local"],"invalid origin")
            guard = budget(folder,k.N,study["dims"],peak)
            previous = []
            entry=dict(arm=arm,part=part,first=trial*17,previous=[],tick=START,save=save,old=source,
                       before=before,binary="local",budget=guard,count=17)
            with process(root/"local",k.N,root/source,root/save,expected_tick=START) as (info,query):
                sample = Resources(info["pid"])
                for slot in range(17):
                    control(device,trial,arm,first,second,slot)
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
    cli.add_argument("phase",choices=("prepare","tests"))
    cli.add_argument("--guest",type=Path)
    args=cli.parse_args()
    if args.phase=="prepare":
        prepare(args.archive.resolve())
    else:
        require(args.guest is not None,"guest")
        run(args.archive.resolve(),args.guest.resolve())
