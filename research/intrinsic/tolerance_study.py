"""H276/H277. Record frozen transfer after local visual tolerance calibration."""
import argparse
import os
from pathlib import Path
import time
import shutil
from observatory import instruction
from observatory.rig import now, snapshot
from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from .audit import require
from . import tolerance_build as build, wording_study as lab, terminal_audit as k
from .hundred import budget, process
from .local_study import capture_turn

desk,START,TASKS,typing=lab.desk,lab.START,lab.TASKS,lab.typing

PAIRS={"H276":lab.PAIRS["H271"],
       "H277":tuple((stem+c,last) for stem in ("Bann","Brianna")
                    for c in "xy" for last in ("Xmint","Ymint"))}
CASES={"H276":lab.CASES["H271"],
       "H277":tuple((p,49+((p+j)%2)) for p in range(8) for j in range(2))}
present=lab.present


def schedule(protocol):
    for i,(_,task) in enumerate(CASES[protocol]):
        yield "joined",i,i,8,task


def gestures(protocol,trial):
    pair=PAIRS[protocol][CASES[protocol][trial][0]]
    yield ["alt","f2"],.65
    yield ["ctrl","a"],0.
    for index,key in enumerate("thunar"):
        yield [key],.69 if index==5 else .04
    yield ["ret"],1.65
    for name in pair:
        yield ["ctrl","shift","n"],.65
        for keys in instruction.keypresses(name):
            yield keys,.045
        yield ["ret"],1.
    yield ["alt","f4"],1.2


def control(device,protocol,trial,first,second,slot):
    def event(tag,item):
        device.log(dict(t=now(),origin="extern",type=tag,values=[trial,slot,item]))
    if slot==0:
        event("restore",first)
        snapshot(device.stream,name=desk.desk.BASE)
        time.sleep(.55)
        for keys,pause in gestures(protocol,trial):
            device.tap(keys)
            time.sleep(pause)
        event("handover","preview")
    elif slot==9:
        event("document",second)
        present(device,second)
        event("handover","own")


def sources():
    return dict(lab.sources(),**{f:journal.fingerprint(Path(__file__).with_name(f))
                for f in ("tolerance_study.py","tolerance_build.py","H276.md","H277.md")})


def setup(root):
    return lab.setup(root.parent/"H271")


def program():
    return Path(os.environ["CARGO_TARGET_DIR"])/"release/examples/retinal_regions"



def reference(root):
    require(root.name in CASES,"unplanned protocol")
    prior=root.parent/"H275"
    v=build.verify(prior)
    return dict(study=root.name,sources=sources(),reference=journal.fingerprint(prior/"study.json"),
                setup=journal.fingerprint(root.parent/"H271/setup/meta.json"),
                artifacts={p:v["artifacts"][p] for p in ("course.nvm","joined","limits.json","retina.json")},
                **{f:v[f] for f in ("iso","dims","nerva","parent","course",
                                    "gap","radius","context","limits","calibration")})


def verify(root):
    v=k.read(root/"study.json")
    require(v==reference(root) and all(journal.fingerprint(root/f)==h for f,h in v["artifacts"].items()),
            "tolerance inherited state")
    return v


def prepare(root):
    study=reference(root)
    require(not any((root/p).exists() for p in ("study.json",*study["artifacts"])),"preserve study")
    for p in study["artifacts"]:
        shutil.copy2(root.parent/"H275"/p,root/p)
    journal.store(root/"study.json",study)
    return study


def run(root,guest):
    study = verify(root) if (root/"study.json").exists() else prepare(root)
    iso,_,_ = setup(root)
    folder = root/"tests"
    require(iso==study["iso"]==(guest/"iso.sha256").read_text().split()[0] and not folder.exists(),
            "guest or output")
    meta=dict(protocol=root.name,role="tests",created=time.time(),runs=[],iso=iso,
              study=journal.fingerprint(root/"study.json"),setup=study["setup"],
              sources=sources(),course=study["course"])
    peak = 0
    with bench.record(guest,folder,desk.desk.old.old.BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,trial,first,second in schedule(root.name):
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
                    control(device,root.name,trial,first,second,slot)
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
