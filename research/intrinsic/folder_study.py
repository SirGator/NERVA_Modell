"""H240. Test the same learned state with and without raw-field transmission."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import folder_desk as desk, folder_build as build, need_study as lab, terminal_audit as k
from .hundred import budget, process
from .local_study import capture_turn

TEST = ("frozen","joined")
NAMES = ("Carch","Ablue","Bbell","Dblue","Aarch","Cblue","Dbell","Bblue")
TASKS = desk.TASKS
START = build.END
typing = lab.typing


def sources():
    files = ("H240.md","folder_study.py","local_study.py")
    return {**lab.sources(),**build.sources(),**{f:journal.fingerprint(Path(__file__).with_name(f)) for f in files}}


def schedule():
    for index,arm in enumerate(TEST):
        for part in range(len(NAMES)):
            yield arm,part,len(NAMES)*index+part,8,34


def setup(root):
    from .folder_lines import references
    iso,bands,_ = lab.setup(root.parent/"H237")
    prior = root.parent/"H239"
    meta,camera = build.calibration(prior)
    require(meta["iso"]==iso,"guest changed")
    return iso,bands,camera,references(prior/"setup",meta["entries"])


def reference(root):
    prior = root.parent/"H239"
    study = build.verify(prior)
    return dict(study="H240",sources=sources(),reference=journal.fingerprint(prior/"study.json"),
                artifacts={p:study["artifacts"][p] for p in (*TEST,"course.nvm")},
                **{f:study[f] for f in ("iso","dims","nerva","parent","course","setup")})


def verify(root):
    study = k.read(root/"study.json")
    require(study==reference(root) and all(journal.fingerprint(root/f)==h
            for f,h in study["artifacts"].items()),"H240 provenance")
    return study


def prepare(root):
    setup(root)
    study = reference(root)
    require(not any((root/p).exists() for p in ("study.json",*study["artifacts"])),"preserve lab")
    for p in study["artifacts"]:
        shutil.copy2(root.parent/"H239"/p,root/p)
    journal.store(root/"study.json",study)
    print("prepared",journal.fingerprint(root/"study.json"),flush=True)


def control(device,trial,arm,first,second,slot):
    def event(tag,item):
        device.log(dict(t=now(),origin="extern",type=tag,values=[trial,slot,item]))
    if slot==0:
        event("restore",first)
        snapshot(device.stream,name=desk.BASE)
        time.sleep(.55)
        for keys,pause in desk.prepare_keys(NAMES[trial%len(NAMES)]):
            device.tap(keys)
            time.sleep(pause)
        event("handover","preview")
    elif slot==9:
        event("document",second)
        desk.old.present(device,TASKS[second])
        event("handover","own")


def run(root,guest):
    study = verify(root)
    iso,_,_,_ = setup(root)
    folder = root/"tests"
    require(iso==study["iso"]==(guest/"iso.sha256").read_text().split()[0] and not folder.exists(),
            "guest or output")
    meta=dict(protocol="H240",role="tests",created=time.time(),runs=[],iso=iso,
              study=journal.fingerprint(root/"study.json"),setup=study["setup"],
              sources=sources(),course=study["course"])
    peak = 0
    with bench.record(guest,folder,desk.old.old.BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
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
