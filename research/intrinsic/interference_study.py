"""H209. Two developments from H203, with and without a timed external Backspace."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.monitor import Resources
from observatory.rig import now, snapshot
from .audit import require
from . import feedback_study as lab, feedback_prepare as prep, live_provisional as previous
from .feedback_desk import name, BLANK
from .hundred import budget, process, sizes
from .local_study import capture_turn
from .terminal_audit import N, read

TRAIN = ("clean", "erase")
TEST = tuple(a+str(n) for a in TRAIN for n in (4,8))
SLOTS = (6, 9, 12, 15)
PARENT = "train/states/view-1.nvm"


def schedule(test):
    for old,part,episodes in lab.schedule(test):
        arm = old.replace("view","clean").replace("reset","erase")
        yield arm, part, episodes


def treatment(test, arm, slot):
    require(arm in (TEST if test else TRAIN) and 0 <= slot < 17, "experiment branch")
    role,restore = lab.phase_at(test, "view4" if test else "view", slot)
    timed = not test and slot in SLOTS
    return role,restore,timed,["backspace"] if timed and arm=="erase" else []


def provenance(root):
    prior = root.parent/"H203"
    original = previous.verify(prior)
    meta = read(prior/"train/meta.json")
    audit = read(prior/"train/audit.json")
    parent = audit["endpoints"][PARENT]
    require(meta["study"]==journal.fingerprint(prior/"study.json") and audit["replayed"] and
            audit["manifest_sha256"]==journal.fingerprint(prior/"train/meta.json") and
            parent["tick"]==24880 and parent["last_action"]==[] and
            parent["sha256"]==journal.fingerprint(prior/PARENT),"training parent")
    files = dict(original["artifacts"])
    files["start.nvm"] = parent["sha256"]
    sources = {p:journal.fingerprint(Path(__file__).with_name(p)) for p in
               ("H209.md","interference_study.py","live_provisional.py","feedback_study.py","local_study.py")}
    return dict(study="H209",iso=original["iso"],parent=parent,dims=original["dims"],setup=original["setup"],
                reference=meta["study"],training=journal.fingerprint(prior/"train/audit.json"),
                native=original["native"],sources=sources,artifacts=files)


def verify(root):
    study = read(root/"study.json")
    require(study==provenance(root) and all(journal.fingerprint(root/f)==study["artifacts"][f]
            for f in prep.FILES) and all(sizes(root/f)==study["dims"] for f in prep.FILES[1:]),"H209 provenance")
    return study


def prepare(root):
    require(not (root/"study.json").exists() and not any((root/f).exists() for f in prep.FILES)
            and shutil.disk_usage(root).free > 16<<30,"fresh output and recording space")
    study = provenance(root)
    (root/"coupled").mkdir()
    for f in prep.FILES:
        shutil.copy2(root.parent/"H203"/(PARENT if f=="start.nvm" else f), root/f)
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",study["parent"]["sha256"],flush=True)


def episode_run(device,take,tmp,folder,query,sample,log,arm,test,i,tick,previous,trial,episode,task):
    for slot in range(17):
        role,restore,timed,interruption = treatment(test,arm,slot)
        if restore:
            device.log(dict(t=now(),origin="extern",type="restore",values=[trial,slot,task]))
            snapshot(device.stream,name=name(task))
            time.sleep(.55)
        if restore or role=="feedback":
            device.log(dict(t=now(),origin="extern",type="handover",values=[trial,slot,role]))
        demo = task%2 if role=="observe" else -1
        obs = capture_turn(device,take,tmp,folder,query,previous,role,demo,slot,tick)
        # capture_turn has already stored the immediate physical outcome. The
        # model sees only the next regular screen and the last genuine own tap.
        if timed:
            if interruption:
                device.tap(interruption, "interference", .055)
            else:
                time.sleep(.055)
            time.sleep(.28)
        row = dict(i=i,arm=arm,trial=trial,episode=episode,task=task,demo_task=demo,
                   slot=slot,perturb=interruption,**obs,system=sample.read())
        print(journal.compact(row),file=log,flush=True)
        tick += 32
        previous = row["sent"]
        i += 1
    return i,tick,previous

def run(guest,root,phase):
    test = phase=="tests"
    study = verify(root)
    folder = root/phase
    iso = (guest/"iso.sha256").read_text().split()[0]
    require(study["iso"]==iso and not folder.exists(),"guest or output")
    meta = dict(protocol="H209",role=phase,created=time.time(),runs=[],iso=iso,
                study=journal.fingerprint(root/"study.json"),setup=study["setup"],sources=study["sources"])
    peak = i = 0
    with bench.record(guest,folder,BLANK) as (device,camera,take,tmp), (folder/"journal.jsonl").open("x") as log:
        (folder/"states").mkdir()
        meta.update(clock=camera.start,devices=classroom.check_device(device.stream,guest,training=False))
        journal.store(folder/"meta.json",meta)
        for arm,part,group in schedule(test):
            binary,old,before,previous,tick = lab.origin(root,arm,part,test,study,meta)
            save = f"{phase}/states/{arm}-{part}.nvm"
            require(journal.fingerprint(root/old)==before,"invalid origin")
            guard = budget(folder,N,sizes(root/binary),peak)
            entry = dict(arm=arm,part=part,first=i,previous=previous,tick=tick,old=old,
                         save=save,before=before,binary=binary,budget=guard)
            with process(root/binary,N,root/old,root/save,expected_tick=tick) as (info,query):
                sample = Resources(info["pid"])
                for trial,episode,task in group:
                    i,tick,previous = episode_run(device,take,tmp,folder,query,sample,log,
                                                       arm,test,i,tick,previous,trial,episode,task)
                    require(test or not previous,"last own action still pending")
                    print(arm,episode,task,tick,i,flush=True)
            require(info["peak"]<guard["reserve"],"unexpected memory usage")
            peak = max(peak,info["peak"])
            entry.update(after=journal.fingerprint(root/save),info=info,count=i-entry["first"],pending=previous)
            meta["runs"].append(entry)
            journal.store(folder/"meta.json",meta)
    meta.update(completed=time.time(),hashes={f:journal.fingerprint(folder/f)
                for f in ("actions.jsonl","journal.jsonl","clock.jsonl","guest.mp4")})
    journal.store(folder/"meta.json",meta)



if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("prepare","train","tests"))
    cli.add_argument("--guest",type=Path)
    args = cli.parse_args()
    if args.phase=="prepare":
        prepare(args.archive.resolve())
    else:
        require(args.guest is not None,"guest")
        run(args.guest.resolve(),args.archive.resolve(),args.phase)
