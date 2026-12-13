"""H234. Each fresh visible assignment follows both possible earlier outcomes."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import transfer_desk as desk, follow_study as lab, terminal_audit as k
from . import contact_library as lib
from .hundred import budget, process
from .local_study import capture_turn

TEST = ("contents","location")
TASKS = desk.TASKS
START = lab.START


def sources():
    files = ("H234.md","transfer_desk.py","transfer_study.py","contact_library.py","successor_build.py")
    return dict(lab.sources(),**{f:journal.fingerprint(Path(__file__).with_name(f)) for f in files})


def schedule():
    for index,arm in enumerate(TEST):
        for part,second in enumerate(desk.SECOND):
            yield arm,part,8*index+part,8+index,second


def typing(events,task,start,end):
    for keys in (["alt","tab"],["ctrl","a"],*instruction.keypresses(TASKS[task]),["ctrl","s"],["alt","tab"]):
        events.tap(keys,start,end)


def setup(root):
    iso,bands,_ = lab.setup(root.parent/"H223")
    folder = root/"setup"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],meta["iso"])==("H234","setup",iso) and
            sorted(meta["devices"])==k.DEVICES and meta["completed"] and
            meta["source"]==journal.fingerprint(Path(desk.__file__)) and
            meta["plan"]==journal.fingerprint(Path(__file__).with_name("H234.md")) and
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
    require(len(set(bands))==len(TASKS)==34,"distinct tasks")
    camera = k.camera(folder,meta["clock"],meta["entries"][0]["start"],last)
    camera["panel_changed_channels"] = panel
    return iso,bands,camera


def reference(root):
    previous = root.parent/"H231"
    checked = root.parent/"setup-H233/results.json"
    result = k.read(checked)
    base = k.read(previous/"study.json")
    audit = k.read(previous/"tests/audit.json")
    require(result["protocol"]=="H233" and result["replayed"] and result["windows"]==136
            and result["samples"]==48 and result["nerva"]==lib.LIBRARY
            and result["source"]==journal.fingerprint(Path(lib.__file__))
            and result["study"]==journal.fingerprint(previous/"study.json")
            and result["reference"]==journal.fingerprint(previous/"tests/audit.json") and audit["replayed"]
            and result["endpoints"]=={key:v["sha256"] for key,v in audit["endpoints"].items()}
            and result["lesson"]["endpoint"]==base["parent"]
            and base["course"]==journal.fingerprint(previous/"course.json")
            and base["iso"]==k.read(root/"setup/meta.json")["iso"],"library replay or lesson")
    return dict(study="H234",iso=base["iso"],dims=base["dims"],training=base["training"],
                reference=result["study"],course=base["course"],nerva=result["nerva"],
                validation=journal.fingerprint(checked),audit=result["reference"],
                setup=journal.fingerprint(root/"setup/meta.json"),sources=sources(),
                parent=base["parent"],artifacts={"successor":result["observers"]["successor"],
                                                "course.nvm":base["parent"]["sha256"]})


def verify(root):
    study = k.read(root/"study.json")
    require(study==reference(root) and all(journal.fingerprint(root/f)==h
            for f,h in study["artifacts"].items()),"H234 provenance")
    return study


def prepare(root):
    setup(root)
    study = reference(root)
    require(not any((root/p).exists() for p in ("study.json",*study["artifacts"])),"preserve lab")
    for p in study["artifacts"]:
        shutil.copy2(root.parent/("H231" if p=="course.nvm" else "setup-H233")/p,root/p)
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
        desk.present(device,TASKS[second])
        event("handover","own")


def run(root,guest):
    study = verify(root)
    iso,_,_ = setup(root)
    folder = root/"tests"
    require(iso==study["iso"]==(guest/"iso.sha256").read_text().split()[0] and not folder.exists(),
            "guest or output")
    meta=dict(protocol="H234",role="tests",created=time.time(),runs=[],iso=iso,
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
                    journal.fingerprint(root/"successor")==study["artifacts"]["successor"],"invalid origin")
            guard = budget(folder,k.N,study["dims"],peak)
            previous = []
            entry=dict(arm=arm,part=part,first=trial*17,previous=[],tick=START,save=save,old=source,
                       before=before,binary="successor",budget=guard,count=17)
            with process(root/"successor",k.N,root/source,root/save,expected_tick=START) as (info,query):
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
    selector=cli.add_mutually_exclusive_group(required=True)
    selector.add_argument("--guest",type=Path)
    selector.add_argument("--prepare",action="store_true")
    args=cli.parse_args()
    if args.prepare:
        prepare(args.archive.resolve())
    else:
        run(args.archive.resolve(),args.guest.resolve())
