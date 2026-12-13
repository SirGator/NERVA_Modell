"""H249. Visual role transfer on a real guest with identical frozen test states."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import role_build as build, role_course as course, role_desk as desk, terminal_audit as k
from .hundred import budget, process
from .local_study import capture_turn

TEST = ("frozen","joined")
START = build.END
TASKS = desk.TASKS
typing = course.need_study.typing


def schedule():
    for index,arm in enumerate(TEST):
        for part in range(8):
            yield arm,part,8*index+part,8,38 if part in (0,3,4,7) else 40


def sources():
    files=("role_study.py","H249.md","local_study.py")
    return dict(course.sources(),**{f:journal.fingerprint(Path(__file__).with_name(f)) for f in files})


def reference(root):
    prior=root.parent/"H248"
    study=k.read(prior/"study.json")
    endpoint=k.read(prior/"course.json")
    require(study["study"]=="H248" and study["sources"]==course.sources()
            and study["course"]==journal.fingerprint(prior/"course.json")
            and study["setup"]==journal.fingerprint(prior/"setup/meta.json")
            and endpoint["restart"] and endpoint["parent_exact"] and endpoint["endpoint"]==study["parent"]
            and endpoint["trace"]==journal.fingerprint(prior/"course.jsonl")
            and study["parent"]["sha256"]==study["artifacts"]["course.nvm"]
            and study["parent"]["tick"]==START,"course or origin")
    return dict(study="H249",sources=sources(),reference=journal.fingerprint(prior/"study.json"),
                artifacts={p:study["artifacts"][p] for p in (*TEST,"course.nvm")},
                **{f:study[f] for f in ("iso","dims","nerva","parent","course","setup")})


def verify(root):
    study=k.read(root/"study.json")
    require(study==reference(root) and all(journal.fingerprint(root/f)==h for f,h in study["artifacts"].items()),
            "H249 provenance")
    return study


def prepare(root):
    study=reference(root)
    require(not any((root/p).exists() for p in ("study.json",*study["artifacts"])),"preserve lab")
    for p in study["artifacts"]:
        shutil.copy2(root.parent/"H248"/p,root/p)
    journal.store(root/"study.json",study)


def control(device,trial,first,second,slot):
    def event(tag,item):
        device.log(dict(t=now(),origin="extern",type=tag,values=[trial,slot,item]))
    if slot==0:
        event("restore",first)
        snapshot(device.stream,name=desk.desk.BASE)
        time.sleep(.55)
        for keys,pause in desk.gestures(desk.TRANSFER[(trial%8)//2]):
            device.tap(keys)
            time.sleep(pause)
        event("handover","preview")
    elif slot==9:
        event("document",second)
        desk.desk.old.present(device,TASKS[second])
        event("handover","own")


def run(root,guest):
    if not (root/'study.json').exists():
        prepare(root)
    study = verify(root)
    iso = study["iso"]
    folder = root/"tests"
    require(iso==study["iso"]==(guest/"iso.sha256").read_text().split()[0] and not folder.exists(),
            "guest or output")
    meta=dict(protocol="H249",role="tests",created=time.time(),runs=[],iso=iso,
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
