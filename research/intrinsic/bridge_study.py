"""H273. Repeat H271 from the same Debian snapshot with the competitive bridge."""
import argparse
import os
from pathlib import Path
import time
from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from .audit import require
from . import bridge_gate as build, wording_study as lab, terminal_audit as k
from .hundred import budget, process
from .local_study import capture_turn

desk,START,TASKS,typing=lab.desk,lab.START,lab.TASKS,lab.typing
CASES={"H273":lab.CASES["H271"]}
PAIRS={"H273":lab.PAIRS["H271"]}


def schedule(protocol):
    require(protocol=="H273","unexpected schedule")
    yield from lab.schedule("H271")


def gestures(protocol,trial):
    require(protocol=="H273","unexpected preparation")
    yield from lab.gestures("H271",trial)


def control(device,protocol,trial,first,second,slot):
    require(protocol=="H273","unexpected desktop")
    lab.control(device,"H271",trial,first,second,slot)


def sources():
    return dict(lab.sources(),**{f:journal.fingerprint(Path(__file__).with_name(f))
                for f in ("bridge_study.py","bridge_gate.py","H273.md")})


def setup(root):
    return lab.setup(root.parent/"H271")


def program():
    return Path(os.environ["CARGO_TARGET_DIR"])/"release/examples/retinal_regions"


def reference(root):
    require(root.name in CASES,"unplanned protocol")
    v=build.verify(root,program())
    return dict(study=root.name,sources=sources(),reference=journal.fingerprint(root/"gate.json"),
                setup=journal.fingerprint(root.parent/"H271/setup/meta.json"),
                **{f:v[f] for f in ("artifacts","iso","dims","nerva","parent","course",
                                    "gap","radius","context","limits","calibration")})


def verify(root):
    v=k.read(root/"study.json")
    require(v==reference(root),"bridge inherited state")
    return v


def prepare(root):
    study=reference(root)
    require(not (root/"study.json").exists(),"preserve study")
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
